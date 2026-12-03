"""Unit tests for the Fighter VTOL upload/read-back check (fake MAVSDK, no vehicle)."""

from __future__ import annotations

import asyncio
import dataclasses
import enum
from types import SimpleNamespace

import pytest

from fighter_vtol.mission.mission_items import (
    HomePosition,
    VehicleAction,
    build_mission_items,
    global_to_local,
    local_to_global,
)
from fighter_vtol.mission.survey_plan import SurveyArea, plan_survey
from fighter_vtol.mission.upload import (
    VtolReadbackError,
    VtolReadbackTolerances,
    VtolUploadRefused,
    check_spec_sequence,
    compare_vtol_readback,
    to_mavsdk_vtol_plan,
    upload_and_verify_vtol,
)

# Illustrative coordinates only; not a surveyed home point or approved area.
HOME = HomePosition(latitude_deg=41.60, longitude_deg=-71.25)


def _specs():
    area = SurveyArea(
        start_north_m=400.0,
        start_east_m=-200.0,
        line_heading_deg=90.0,
        line_length_m=400.0,
        cross_track_width_m=300.0,
        line_spacing_m=60.0,
    )
    return build_mission_items(plan_survey(area), HOME)


class _VehicleAction(enum.Enum):
    NONE = 0
    TAKEOFF = 1
    LAND = 2
    TRANSITION_TO_FW = 3
    TRANSITION_TO_MC = 4


class _CameraAction(enum.Enum):
    NONE = 0


@dataclasses.dataclass
class _Item:
    latitude_deg: float
    longitude_deg: float
    relative_altitude_m: float
    speed_m_s: float
    is_fly_through: bool
    gimbal_pitch_deg: float
    gimbal_yaw_deg: float
    camera_action: object
    loiter_time_s: float
    camera_photo_interval_s: float
    acceptance_radius_m: float
    yaw_deg: float
    camera_photo_distance_m: float
    vehicle_action: object

    VehicleAction = _VehicleAction
    CameraAction = _CameraAction


@dataclasses.dataclass
class _Plan:
    mission_items: list


FAKE_MISSION = SimpleNamespace(MissionItem=_Item, MissionPlan=_Plan)


class _FakeMission:
    """Stores the uploaded plan; ``tamper`` edits what download returns."""

    def __init__(self, tamper=None):
        self.uploaded = None
        self.tamper = tamper
        self.calls: list[str] = []

    async def upload_mission(self, plan):
        self.calls.append("upload")
        self.uploaded = plan

    async def download_mission(self):
        self.calls.append("download")
        items = [dataclasses.replace(item) for item in self.uploaded.mission_items]
        if self.tamper:
            items = self.tamper(items)
        return _Plan(items)


def _run(drone, specs, **kwargs):
    return asyncio.run(upload_and_verify_vtol(drone, specs, HOME, FAKE_MISSION, **kwargs))


def test_clean_round_trip_verifies_every_item_and_sends_only_upload_and_download() -> None:
    specs = _specs()
    mission = _FakeMission()
    assert _run(SimpleNamespace(mission=mission), specs) == len(specs)
    assert mission.calls == ["upload", "download"]
    sent = mission.uploaded.mission_items
    assert [i.vehicle_action.name for i in sent] == [s.vehicle_action.value for s in specs]
    assert sent[0].vehicle_action is _VehicleAction.TAKEOFF
    assert sent[1].vehicle_action is _VehicleAction.TRANSITION_TO_FW
    assert sent[-2].vehicle_action is _VehicleAction.TRANSITION_TO_MC
    assert sent[-1].vehicle_action is _VehicleAction.LAND
    # Speed is left to PX4's fixed-wing settings.
    assert all(i.speed_m_s != i.speed_m_s for i in sent)  # NaN


def test_dropped_transition_on_readback_is_refused() -> None:
    def drop_transition(items):
        return [items[0]] + items[2:]

    with pytest.raises(VtolReadbackError) as exc:
        _run(SimpleNamespace(mission=_FakeMission(drop_transition)), _specs())
    text = "; ".join(exc.value.mismatches)
    assert "downloaded" in text and "uploaded" in text
    assert "vehicle action" in text


def test_changed_vehicle_action_is_refused_even_when_positions_match() -> None:
    def swap_action(items):
        items[1].vehicle_action = _VehicleAction.NONE
        return items

    with pytest.raises(VtolReadbackError) as exc:
        _run(SimpleNamespace(mission=_FakeMission(swap_action)), _specs())
    assert exc.value.mismatches == ("item 1 vehicle action NONE; planned TRANSITION_TO_FW",)


def test_position_altitude_and_fly_through_changes_are_each_reported() -> None:
    def tamper(items):
        north, east = global_to_local(HOME, items[2].latitude_deg, items[2].longitude_deg)
        lat, lon = local_to_global(HOME, north + 0.5, east)  # 0.5 m north of item 2
        items[2].latitude_deg, items[2].longitude_deg = lat, lon
        items[3].relative_altitude_m += 1.0
        items[4].is_fly_through = not items[4].is_fly_through
        return items

    with pytest.raises(VtolReadbackError) as exc:
        _run(SimpleNamespace(mission=_FakeMission(tamper)), _specs())
    text = "; ".join(exc.value.mismatches)
    assert "item 2 position differs by 0.50 m" in text
    assert "item 3 altitude" in text
    assert "item 4 fly-through" in text


def test_differences_inside_tolerance_pass() -> None:
    def nudge(items):
        items[2].relative_altitude_m += 0.04
        return items

    specs = _specs()
    assert _run(SimpleNamespace(mission=_FakeMission(nudge)), specs) == len(specs)
    with pytest.raises(VtolReadbackError):
        _run(
            SimpleNamespace(mission=_FakeMission(nudge)),
            specs,
            tolerances=VtolReadbackTolerances(altitude_m=0.01),
        )


@pytest.mark.parametrize(
    "bad",
    [
        lambda i: setattr(i, "latitude_deg", float("nan")),
        lambda i: setattr(i, "vehicle_action", "TAKEOFF"),  # not an enum member
        lambda i: delattr(i, "relative_altitude_m"),
    ],
)
def test_malformed_downloaded_items_are_mismatches_not_passes(bad) -> None:
    specs = _specs()
    items = [
        SimpleNamespace(
            latitude_deg=s.latitude_deg,
            longitude_deg=s.longitude_deg,
            relative_altitude_m=s.relative_altitude_m,
            is_fly_through=s.is_fly_through,
            vehicle_action=getattr(_VehicleAction, s.vehicle_action.value),
        )
        for s in specs
    ]
    assert compare_vtol_readback(specs, items, HOME) == []
    bad(items[0])
    assert compare_vtol_readback(specs, items, HOME) != []


def test_empty_download_is_refused() -> None:
    def empty(items):
        return []

    with pytest.raises(VtolReadbackError, match="downloaded 0 items"):
        _run(SimpleNamespace(mission=_FakeMission(empty)), _specs())


def test_bad_sequence_is_refused_before_anything_is_sent() -> None:
    specs = list(_specs())
    reordered = [specs[1], specs[0]] + specs[2:]
    mission = _FakeMission()
    with pytest.raises(VtolUploadRefused, match="must start with TAKEOFF"):
        _run(SimpleNamespace(mission=mission), reordered)
    assert mission.calls == []

    mid_action = specs[:3] + [dataclasses.replace(specs[3], vehicle_action=VehicleAction.LAND)]
    mid_action += specs[4:]
    assert "only plain fixed-wing waypoints" in "; ".join(check_spec_sequence(mid_action))
    assert check_spec_sequence(specs[:4]) == ["mission has 4 items; at least 5 are required"]
    nan_item = [dataclasses.replace(specs[0], relative_altitude_m=float("nan"))] + specs[1:]
    assert "non-finite" in "; ".join(check_spec_sequence(nan_item))


def test_mission_module_without_vtol_actions_is_refused_before_upload() -> None:
    class _McOnly(enum.Enum):
        NONE = 0
        TAKEOFF = 1
        LAND = 2

    @dataclasses.dataclass
    class _OldItem(_Item):
        VehicleAction = _McOnly

    mission = _FakeMission()
    old_module = SimpleNamespace(MissionItem=_OldItem, MissionPlan=_Plan)
    with pytest.raises(VtolUploadRefused, match="TRANSITION_TO_FW"):
        asyncio.run(
            upload_and_verify_vtol(SimpleNamespace(mission=mission), _specs(), HOME, old_module)
        )
    assert mission.calls == []
    with pytest.raises(VtolUploadRefused):
        to_mavsdk_vtol_plan(_specs(), old_module)


def test_invalid_home_is_refused_before_upload() -> None:
    mission = _FakeMission()
    with pytest.raises(ValueError):
        asyncio.run(
            upload_and_verify_vtol(
                SimpleNamespace(mission=mission),
                _specs(),
                HomePosition(latitude_deg=float("nan"), longitude_deg=0.0),
                FAKE_MISSION,
            )
        )
    assert mission.calls == []
