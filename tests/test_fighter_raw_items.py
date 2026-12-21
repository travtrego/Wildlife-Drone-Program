"""Tests for the raw MAVLink encoding of the Fighter VTOL mission.

Pure data only: no MAVSDK, no PX4. The PX4 check below is a transcription of
PX4 ``6041c961`` ``src/modules/mavlink/mavlink_command_params.hpp`` for the
four commands this encoding uses; it is not PX4 itself, and passing it is not
SITL evidence.
"""

from __future__ import annotations

import asyncio
import dataclasses
import math
from types import SimpleNamespace

import pytest

from fighter_vtol.mission.mission_items import HomePosition, build_mission_items
from fighter_vtol.mission.raw_items import (
    INT32_UNUSED,
    MAV_CMD_DO_VTOL_TRANSITION,
    MAV_CMD_NAV_LAND,
    MAV_CMD_NAV_TAKEOFF,
    MAV_CMD_NAV_WAYPOINT,
    MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
    MAV_FRAME_MISSION,
    RawItem,
    build_raw_items,
    compare_raw_readback,
    to_mavsdk_raw_items,
)
from fighter_vtol.mission.survey_plan import SurveyArea, plan_survey
from fighter_vtol.mission.upload import (
    VtolReadbackError,
    VtolUploadRefused,
    upload_and_verify_vtol_raw,
)

HOME = HomePosition(latitude_deg=41.60, longitude_deg=-71.25)  # illustrative only
AREA = SurveyArea(400.0, -200.0, 90.0, 400.0, 300.0, 60.0)


def _specs():
    return build_mission_items(plan_survey(AREA), HOME)


# --- PX4 6041c961 mission-item param validation (transcribed) -----------------
# mask bits 0-3 = params 1-4, bits 4-6 = params 5-7 (x, y, z). A param outside the
# mask must be "unset": float NaN or 0.0; int32 x/y INT32_MAX or INT32_MIN.
PX4_6041C961_MISSION_MASK = {
    MAV_CMD_NAV_WAYPOINT: 0x7B,
    MAV_CMD_NAV_LAND: 0x7B,
    MAV_CMD_NAV_TAKEOFF: 0x78 | 0x01,  # + p1 override for FW/VTOL/MC
    MAV_CMD_DO_VTOL_TRANSITION: 0x03,
}


def _unset_float(v: float) -> bool:
    return math.isnan(v) or v == 0.0


def px4_first_bad_param(item: RawItem) -> int:
    """0 if PX4 6041c961 would accept the item's params, else the 1-based bad param."""

    mask = PX4_6041C961_MISSION_MASK[item.command]
    for i, v in enumerate((item.param1, item.param2, item.param3, item.param4)):
        if not (mask >> i) & 1 and not _unset_float(v):
            return i + 1
    if not (mask >> 4) & 1 and item.x not in (2**31 - 1, -(2**31)):
        return 5
    if not (mask >> 5) & 1 and item.y not in (2**31 - 1, -(2**31)):
        return 6
    if not (mask >> 6) & 1 and not _unset_float(item.z):
        return 7
    return 0


def test_every_encoded_item_passes_px4_param_table() -> None:
    items = build_raw_items(_specs())
    assert [px4_first_bad_param(i) for i in items] == [0] * len(items)


def test_mavsdk_style_transition_is_what_px4_rejects() -> None:
    """Regression for 2026-12-21: MAVSDK 3.17.2 put lat/lon/alt on the transition."""

    good = next(i for i in build_raw_items(_specs()) if i.command == MAV_CMD_DO_VTOL_TRANSITION)
    mavsdk_style = dataclasses.replace(good, x=int(41.6e7), y=int(-71.25e7), z=40.0)
    assert px4_first_bad_param(mavsdk_style) == 5  # MAV_MISSION_INVALID_PARAM5_X


# --- encoding -------------------------------------------------------------------


def test_sequence_and_commands() -> None:
    specs = _specs()
    items = build_raw_items(specs)
    assert len(items) == len(specs) + 2  # each transition adds a DO_VTOL_TRANSITION
    assert [i.seq for i in items] == list(range(len(items)))
    assert [i.current for i in items] == [1] + [0] * (len(items) - 1)
    assert {i.autocontinue for i in items} == {1}
    assert {i.mission_type for i in items} == {0}
    commands = [i.command for i in items]
    assert commands[:3] == [MAV_CMD_NAV_TAKEOFF, MAV_CMD_NAV_WAYPOINT, MAV_CMD_DO_VTOL_TRANSITION]
    assert commands[-3:] == [MAV_CMD_NAV_WAYPOINT, MAV_CMD_DO_VTOL_TRANSITION, MAV_CMD_NAV_LAND]
    assert set(commands[3:-3]) == {MAV_CMD_NAV_WAYPOINT}
    assert items[2].source_index == 1 and items[-2].source_index == len(specs) - 2


def test_transition_items_carry_only_state() -> None:
    fw, mc = [i for i in build_raw_items(_specs()) if i.command == MAV_CMD_DO_VTOL_TRANSITION]
    for item, state in ((fw, 4.0), (mc, 3.0)):
        assert item.frame == MAV_FRAME_MISSION
        assert item.param1 == state and item.param2 == 0.0
        assert math.isnan(item.param3) and math.isnan(item.param4)
        assert item.x == item.y == INT32_UNUSED and math.isnan(item.z)


def test_positions_altitudes_and_waypoint_defaults() -> None:
    specs = _specs()
    items = build_raw_items(specs)
    for item in items:
        if item.command == MAV_CMD_DO_VTOL_TRANSITION:
            continue
        spec = specs[item.source_index]
        assert item.frame == MAV_FRAME_GLOBAL_RELATIVE_ALT_INT
        assert abs(item.x / 1e7 - spec.latitude_deg) <= 0.5e-7
        assert abs(item.y / 1e7 - spec.longitude_deg) <= 0.5e-7
        want_z = 0.0 if item.command == MAV_CMD_NAV_LAND else spec.relative_altitude_m
        assert item.z == want_z
        if item.command == MAV_CMD_NAV_WAYPOINT:
            assert (item.param1, item.param2) == (
                (0.0, 3.0) if spec.is_fly_through else (0.5, 1.0)
            )
            assert item.param3 == 0.0 and math.isnan(item.param4)


def test_to_mavsdk_raw_items_uses_positional_field_order() -> None:
    seen = []

    def cls(*args):
        seen.append(args)
        return args

    item = build_raw_items(_specs())[0]
    to_mavsdk_raw_items([item], SimpleNamespace(MissionItem=cls))
    assert seen == [
        (item.seq, item.frame, item.command, item.current, item.autocontinue, item.param1,
         item.param2, item.param3, item.param4, item.x, item.y, item.z, item.mission_type)
    ]


# --- read-back ------------------------------------------------------------------


def _copy(items):
    return [dataclasses.replace(i) for i in items]


def test_identical_readback_has_no_mismatch() -> None:
    items = build_raw_items(_specs())
    assert compare_raw_readback(items, _copy(items), HOME) == []


def test_px4_normalising_unused_params_is_not_a_mismatch() -> None:
    items = build_raw_items(_specs())
    got = _copy(items)
    got = [dataclasses.replace(i, param2=0.0, param3=float("nan"), param4=0.0) for i in got]
    got = [
        dataclasses.replace(i, x=0, y=0, z=0.0) if i.command == MAV_CMD_DO_VTOL_TRANSITION else i
        for i in got
    ]
    assert compare_raw_readback(items, got, HOME) == []


@pytest.mark.parametrize(
    "tamper, fragment",
    [
        (lambda g: g[:-1], "downloaded 30 raw items; uploaded 31"),
        (lambda g: [g[0], g[1], *g[3:]], "raw item 2 command 16; planned 3000"),
        (lambda g: g[:2] + [dataclasses.replace(g[2], param1=3.0)] + g[3:],
         "raw item 2 transition state 3.0; planned 4"),
        (lambda g: g[:5] + [dataclasses.replace(g[5], x=g[5].x + 100)] + g[6:],
         "raw item 5 position differs"),
        (lambda g: g[:5] + [dataclasses.replace(g[5], z=g[5].z + 1.0)] + g[6:],
         "raw item 5 altitude"),
        (lambda g: g[:5] + [dataclasses.replace(g[5], param1=0.5)] + g[6:],
         "raw item 5 hold time"),
        (lambda g: g[:5] + [dataclasses.replace(g[5], frame=3)] + g[6:],
         "raw item 5 frame 3"),
        (lambda g: g[:5] + [SimpleNamespace(command=16)] + g[6:],
         "raw item 5 is missing a required field"),
        (lambda g: g[:5] + [dataclasses.replace(g[5], z=float("nan"))] + g[6:],
         "raw item 5 has non-finite position values"),
    ],
)
def test_readback_differences_are_reported(tamper, fragment) -> None:
    items = build_raw_items(_specs())
    mismatches = compare_raw_readback(items, tamper(_copy(items)), HOME)
    assert any(fragment in m for m in mismatches), mismatches


# --- upload_and_verify_vtol_raw -------------------------------------------------


class _Drone:
    def __init__(self, tamper=None):
        self.calls = []
        self.uploaded = None
        self._tamper = tamper
        self.mission_raw = SimpleNamespace(upload_mission=self._up, download_mission=self._down)

    async def _up(self, items):
        self.calls.append("upload")
        self.uploaded = list(items)

    async def _down(self):
        self.calls.append("download")
        got = _copy(self.uploaded)
        return self._tamper(got) if self._tamper else got


RAW_MODULE = SimpleNamespace(MissionItem=lambda *a: RawItem(*a))


def test_raw_upload_passes_and_counts_raw_items() -> None:
    drone = _Drone()
    count = asyncio.run(upload_and_verify_vtol_raw(drone, _specs(), HOME, RAW_MODULE))
    assert count == len(drone.uploaded) == len(_specs()) + 2
    assert drone.calls == ["upload", "download"]


def test_raw_upload_refuses_bad_sequence_before_sending() -> None:
    drone = _Drone()
    with pytest.raises(VtolUploadRefused, match="TAKEOFF then TRANSITION_TO_FW"):
        asyncio.run(upload_and_verify_vtol_raw(drone, _specs()[1:], HOME, RAW_MODULE))
    assert drone.calls == []


def test_raw_upload_refuses_module_without_mission_item() -> None:
    drone = _Drone()
    with pytest.raises(VtolUploadRefused, match="no MissionItem"):
        asyncio.run(upload_and_verify_vtol_raw(drone, _specs(), HOME, SimpleNamespace()))
    assert drone.calls == []


def test_raw_upload_mismatch_raises_readback_error() -> None:
    drone = _Drone(tamper=lambda g: g[:-1])
    with pytest.raises(VtolReadbackError, match="downloaded 30 raw items"):
        asyncio.run(upload_and_verify_vtol_raw(drone, _specs(), HOME, RAW_MODULE))
    assert drone.calls == ["upload", "download"]
