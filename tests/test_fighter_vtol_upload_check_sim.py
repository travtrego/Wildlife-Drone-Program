"""Fighter VTOL SITL upload/read-back entry point (simulation/mavsdk/vtol_upload_check.py).

Fakes only: no MAVSDK, no simulator, no vehicle. Parameter values below are
hand-written test values, not read from PX4 or from any aircraft.
"""

from __future__ import annotations

import asyncio
import dataclasses
import enum
import json
from types import SimpleNamespace

import pytest

from fighter_vtol.mission.px4_limits import VTOL_PX4_LIMIT_PARAMS, VtolPx4LimitsRefused
from fighter_vtol.mission.survey_plan import SurveyArea, SurveyPlanError
from fighter_vtol.mission.upload import VtolReadbackError
from shared.autonomy.sitl import SitlMissionConfig
from simulation.mavsdk import vtol_upload_check as check
from simulation.mavsdk.vtol_upload_check import (
    MISSION_MAY_HAVE_CHANGED,
    VtolSitlRefused,
    load_survey_area,
    main,
    refusal_lines,
    run_vtol_upload_check,
)

CONFIG = SitlMissionConfig(connection_timeout_s=1.0, health_timeout_s=1.0)
AREA = SurveyArea(
    start_north_m=400.0,
    start_east_m=-200.0,
    line_heading_deg=90.0,
    line_length_m=400.0,
    cross_track_width_m=300.0,
    line_spacing_m=60.0,
)
# Hand-written test values that satisfy every rule in fighter_vtol.mission.px4_limits.
PARAMS: dict[str, object] = {
    "VT_TYPE": 2,
    "FW_AIRSPD_MIN": 12.0,
    "FW_AIRSPD_TRIM": 16.0,
    "FW_AIRSPD_MAX": 22.0,
    "FW_R_LIM": 45.0,
    "NAV_LOITER_RAD": 80.0,
    "VT_B_DEC_MSS": 2.0,
    "GF_MAX_HOR_DIST": 1500.0,
    "GF_MAX_VER_DIST": 120.0,
    "GF_ACTION": 3,
    "RTL_RETURN_ALT": 60.0,
}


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


@dataclasses.dataclass
class _RawItem:
    """Positional fields in MAVSDK 3.x ``mission_raw.MissionItem`` order."""

    seq: int
    frame: int
    command: int
    current: int
    autocontinue: int
    param1: float
    param2: float
    param3: float
    param4: float
    x: int
    y: int
    z: float
    mission_type: int


FAKE_MISSION_RAW = SimpleNamespace(MissionItem=_RawItem)


def _stream(*values):
    def factory():
        async def generate():
            for value in values:
                yield value

        return generate()

    return factory


class FakeDrone:
    """Records every call so tests can assert exactly what was sent."""

    def __init__(
        self,
        *,
        armed=(False,),
        in_air=(False,),
        params=None,
        param_errors=None,
        tamper=None,
    ):
        self.calls: list[str] = []
        self.uploaded = None
        self._params = dict(PARAMS if params is None else params)
        self._param_errors = param_errors or {}
        self._tamper = tamper
        health = SimpleNamespace(is_global_position_ok=True, is_home_position_ok=True)
        self.core = SimpleNamespace(connection_state=_stream(SimpleNamespace(is_connected=True)))
        self.telemetry = SimpleNamespace(
            health=_stream(health),
            home=_stream(SimpleNamespace(latitude_deg=47.397742, longitude_deg=8.545594)),
            armed=_stream(*armed),
            in_air=_stream(*in_air),
        )
        self.param = SimpleNamespace(get_param_int=self._get_param, get_param_float=self._get_param)
        self.mission_raw = SimpleNamespace(
            upload_mission=self._upload, download_mission=self._download
        )

    async def connect(self, system_address):
        self.calls.append(f"connect {system_address}")

    async def _get_param(self, name):
        self.calls.append(f"param {name}")
        if name in self._param_errors:
            raise self._param_errors[name]
        if name not in self._params:
            raise RuntimeError("ParamError: WRONG_TYPE or not found")
        return self._params[name]

    async def _upload(self, items):
        self.calls.append("upload")
        self.uploaded = list(items)

    async def _download(self):
        self.calls.append("download")
        items = [dataclasses.replace(item) for item in self.uploaded]
        if self._tamper:
            items = self._tamper(items)
        return items

    def sent(self) -> list[str]:
        """Calls that change vehicle state (here only an upload is possible)."""

        return [c for c in self.calls if c == "upload"]


def _run(drone, config=CONFIG, area=AREA, lines=None):
    out = lines.append if lines is not None else (lambda _line: None)
    return asyncio.run(
        run_vtol_upload_check(
            config, area, drone=drone, mission_raw_module=FAKE_MISSION_RAW, out=out
        )
    )


def test_pass_uploads_once_reads_back_and_reports_vehicle_actions() -> None:
    drone = FakeDrone()
    lines: list[str] = []
    result = _run(drone, lines=lines)
    # 29 planned items -> 31 raw items: each transition is a waypoint + DO_VTOL_TRANSITION.
    assert result.item_count == len(drone.uploaded) == 31
    commands = [item.command for item in drone.uploaded]
    assert commands[:3] == [22, 16, 3000]  # NAV_TAKEOFF, NAV_WAYPOINT, DO_VTOL_TRANSITION
    assert commands[-3:] == [16, 3000, 21]  # ... NAV_WAYPOINT, DO_VTOL_TRANSITION, NAV_LAND
    assert set(commands[3:-3]) == {16}
    assert [item.param1 for item in drone.uploaded if item.command == 3000] == [4.0, 3.0]
    assert [item.seq for item in drone.uploaded] == list(range(31))
    assert drone.calls[0] == "connect udpin://127.0.0.1:14540"
    assert drone.calls[-2:] == ["upload", "download"]
    assert [c for c in drone.calls if c.startswith("param ")] == [
        f"param {name}" for name in VTOL_PX4_LIMIT_PARAMS
    ]
    assert dict(result.px4_values) == PARAMS
    assert lines[-1].startswith("PASS: 31 VTOL mission items")


@pytest.mark.parametrize(
    "address",
    [
        "udpin://0.0.0.0:14540",
        "udp://192.168.1.20:14540",
        "tcp://127.0.0.1:5760",
        "serial:///dev/ttyACM0:57600",
        "udpin://127.0.0.1:14550",
    ],
)
def test_non_sitl_endpoints_refuse_before_connecting(address) -> None:
    drone = FakeDrone()
    with pytest.raises(ValueError, match="simulation-only"):
        _run(drone, config=dataclasses.replace(CONFIG, system_address=address))
    assert drone.calls == []


def test_unplannable_area_refuses_before_connecting() -> None:
    drone = FakeDrone()
    too_close = dataclasses.replace(AREA, start_north_m=50.0, start_east_m=0.0)
    with pytest.raises(SurveyPlanError):
        _run(drone, area=too_close)
    assert drone.calls == []


@pytest.mark.parametrize(
    ("armed", "in_air", "fragment"),
    [
        ((True,), (False,), "armed reads True"),
        ((False,), (True,), "in_air reads True"),
        ((None,), (False,), "armed reads None"),
        ((0,), (False,), "armed reads 0"),
    ],
)
def test_armed_airborne_or_unclear_state_refuses_without_upload(armed, in_air, fragment) -> None:
    drone = FakeDrone(armed=armed, in_air=in_air)
    with pytest.raises(VtolSitlRefused, match=fragment):
        _run(drone)
    assert drone.sent() == []
    assert not any(c.startswith("param ") for c in drone.calls)


def test_ended_state_stream_refuses() -> None:
    drone = FakeDrone(armed=())
    with pytest.raises(VtolSitlRefused, match="armed telemetry stream ended"):
        _run(drone)
    assert drone.sent() == []


def test_px4_contradiction_refuses_without_upload() -> None:
    drone = FakeDrone(params={**PARAMS, "GF_MAX_HOR_DIST": 0.0, "FW_AIRSPD_TRIM": 20.0})
    with pytest.raises(VtolPx4LimitsRefused) as info:
        _run(drone)
    text = "; ".join(info.value.reasons)
    assert "GF_MAX_HOR_DIST" in text and "FW_AIRSPD_TRIM" in text
    assert drone.sent() == []


def test_unreadable_parameter_is_recorded_and_refuses() -> None:
    drone = FakeDrone(param_errors={"VT_B_DEC_MSS": RuntimeError("ParamError: TIMEOUT")})
    with pytest.raises(VtolPx4LimitsRefused) as info:
        _run(drone)
    assert "read failed (RuntimeError" in str(info.value.values["VT_B_DEC_MSS"])
    assert drone.sent() == []


def test_parameter_timeout_is_recorded_and_refuses(monkeypatch) -> None:
    drone = FakeDrone()

    async def never(name):
        await asyncio.sleep(10)

    drone.param.get_param_float = never
    with pytest.raises(VtolPx4LimitsRefused) as info:
        _run(drone, config=dataclasses.replace(CONFIG, health_timeout_s=0.01))
    assert info.value.values["FW_R_LIM"] == "no reply within 0.01 s"
    assert drone.sent() == []


def test_readback_dropping_a_transition_refuses() -> None:
    def drop_forward_transition(items):
        del items[2]  # the DO_VTOL_TRANSITION to fixed-wing
        return items

    drone = FakeDrone(tamper=drop_forward_transition)
    with pytest.raises(VtolReadbackError, match="raw item 2 command 16; planned 3000"):
        _run(drone)
    assert drone.calls[-2:] == ["upload", "download"]


def test_refusal_lines_list_reasons_and_px4_values() -> None:
    error = VtolPx4LimitsRefused(("PX4 GF_MAX_HOR_DIST = 0",), {"GF_MAX_HOR_DIST": 0.0})
    lines = refusal_lines(error)
    assert lines[0].startswith("REFUSED (VtolPx4LimitsRefused)")
    assert lines[1] == "  - PX4 GF_MAX_HOR_DIST = 0"
    assert '"GF_MAX_HOR_DIST": 0.0' in lines[2]
    readback = refusal_lines(VtolReadbackError(["item 1 vehicle action NONE"]))
    assert "nothing further was sent" not in readback[0]
    assert readback[1] == MISSION_MAY_HAVE_CHANGED
    assert readback[2] == "  - item 1 vehicle action NONE"


# --- state re-checked right before upload; honest messages after upload ----------
# (audit 2026-12-21)


def _changing(*values):
    """A telemetry stream whose first value differs per subscription."""

    calls = iter(values)

    def factory():
        value = next(calls)

        async def generate():
            yield value

        return generate()

    return factory


@pytest.mark.parametrize("stream", ["armed", "in_air"])
def test_state_change_after_param_reads_refuses_before_upload(stream) -> None:
    drone = FakeDrone()
    setattr(drone.telemetry, stream, _changing(False, True))  # 1st check ok, 2nd not
    with pytest.raises(VtolSitlRefused, match=f"{stream} reads True"):
        _run(drone)
    assert drone.sent() == []
    assert any(c.startswith("param ") for c in drone.calls)  # second check came after params


def test_second_state_check_is_immediately_before_upload() -> None:
    drone = FakeDrone()
    armed = drone.telemetry.armed
    checked_at: list[int] = []  # number of recorded calls when armed was read

    def tracking():
        checked_at.append(len(drone.calls))
        return armed()

    drone.telemetry.armed = tracking
    _run(drone)
    upload_at = drone.calls.index("upload")
    last_param = max(i for i, c in enumerate(drone.calls) if c.startswith("param "))
    assert len(checked_at) == 2
    assert checked_at[0] <= min(i for i, c in enumerate(drone.calls) if c.startswith("param "))
    # Second read after every parameter read, with no other call before the upload.
    assert last_param < checked_at[1] == upload_at


def test_readback_mismatch_warns_that_the_mission_may_have_changed() -> None:
    def drop(items):
        del items[2]
        return items

    lines: list[str] = []
    with pytest.raises(VtolReadbackError):
        _run(FakeDrone(tamper=drop), lines=lines)
    assert lines[-1] == MISSION_MAY_HAVE_CHANGED


def test_upload_transport_error_warns_that_the_mission_may_have_changed() -> None:
    drone = FakeDrone()

    async def broken(plan):
        drone.calls.append("upload")
        raise RuntimeError("MissionError: TIMEOUT")

    drone.mission_raw.upload_mission = broken
    lines: list[str] = []
    with pytest.raises(RuntimeError, match="TIMEOUT"):
        _run(drone, lines=lines)
    assert lines[-1] == MISSION_MAY_HAVE_CHANGED


def test_refusal_before_upload_does_not_claim_the_mission_changed() -> None:
    lines: list[str] = []
    with pytest.raises(VtolSitlRefused):
        _run(FakeDrone(armed=(True,)), lines=lines)
    assert MISSION_MAY_HAVE_CHANGED not in lines


def _write(tmp_path, payload) -> str:
    path = tmp_path / "survey.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


def test_default_survey_file_loads_and_matches_test_area() -> None:
    here = check.Path(check.__file__).parent
    assert load_survey_area(here / "fighter_vtol_survey_sitl.json") == AREA


@pytest.mark.parametrize(
    "payload",
    [
        {"survey_area": {**dataclasses.asdict(AREA), "extra": 1.0}},
        {
            "survey_area": {
                k: v for k, v in dataclasses.asdict(AREA).items() if k != "line_spacing_m"
            }
        },
        {"survey_area": {**dataclasses.asdict(AREA), "line_spacing_m": True}},
        {"survey_area": {**dataclasses.asdict(AREA), "line_spacing_m": "60"}},
        {"survey_area": dataclasses.asdict(AREA), "home": [0, 0]},
        [dataclasses.asdict(AREA)],
    ],
)
def test_malformed_survey_file_is_rejected(tmp_path, payload) -> None:
    with pytest.raises(ValueError):
        load_survey_area(_write(tmp_path, payload))


def test_invalid_survey_values_are_rejected(tmp_path) -> None:
    payload = {"survey_area": {**dataclasses.asdict(AREA), "line_spacing_m": 0.0}}
    with pytest.raises(ValueError, match="line_spacing_m"):
        load_survey_area(_write(tmp_path, payload))


def test_plan_only_prints_plan_without_connecting(capsys, monkeypatch) -> None:
    def forbid(*_args, **_kwargs):
        raise AssertionError("plan-only must not run the vehicle check")

    monkeypatch.setattr(check, "run_vtol_upload_check", forbid)
    assert main(["--plan-only"]) == 0
    out = capsys.readouterr().out
    assert "vtol_takeoff" in out and "transition_to_fw" in out and "vtol_land" in out
    assert out.strip().endswith("PLAN ONLY: no connection opened, nothing uploaded.")


def test_main_rejects_remote_config_before_reading_survey(tmp_path) -> None:
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"system_address": "udp://10.0.0.5:14540"}), encoding="utf-8")
    with pytest.raises(ValueError, match="simulation-only"):
        main(["--config", str(config), "--survey", str(tmp_path / "missing.json")])


def test_main_reports_refusal_with_exit_code_2(capsys, monkeypatch) -> None:
    async def refuse(*_args, **_kwargs):
        raise VtolSitlRefused(["PX4 armed reads True; upload only while disarmed"])

    monkeypatch.setattr(check, "run_vtol_upload_check", refuse)
    assert main([]) == 2
    out = capsys.readouterr().out
    assert "REFUSED (VtolSitlRefused)" in out and "armed reads True" in out


def test_module_does_not_import_mavsdk_at_import_time() -> None:
    source = check.Path(check.__file__).read_text(encoding="utf-8")
    top_level = source.split("async def run_vtol_upload_check", 1)[0]
    assert "import mavsdk" not in top_level and "from mavsdk" not in top_level
