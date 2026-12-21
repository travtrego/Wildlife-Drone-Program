"""PX4 standard-VTOL SITL survey upload and read-back check (Fighter mission code).

Simulation only. Not yet run against PX4 SITL; unit-tested with fakes.

What it does, in order, stopping at the first refusal:

1. Refuses any vehicle address other than the loopback SITL endpoint (the same
   guard as the X500 scripts: ``shared.autonomy.sitl``), before anything else.
2. Reads a survey-area file and plans the survey with the Fighter model inputs
   (``fighter_vtol.mission.survey_plan``). A plan the planner rejects stops here,
   before any connection. ``--plan-only`` prints the plan and stops here too.
3. Connects, waits for position/home health and reads PX4 home.
4. Refuses unless PX4 reports the vehicle disarmed and not in the air, so an
   active mission is never replaced.
5. Reads the PX4 parameters in ``VTOL_PX4_LIMIT_PARAMS`` once each (read-only)
   and refuses when the plan contradicts them
   (``fighter_vtol.mission.px4_limits``).
6. Builds global mission items from PX4 home (re-checked against the same
   planner limits), checks again that PX4 reports disarmed and on the ground
   immediately before the upload, uploads them as raw MAVLink items through
   MAVSDK ``MissionRaw`` (``fighter_vtol.mission.raw_items``; the ``Mission``
   plugin's transition items were rejected by PX4 on 2026-12-21), downloads the
   mission back and refuses on any difference in count, order, command, frame,
   position, altitude, hold time or transition state (``fighter_vtol.mission.upload``).
   The second state check narrows the window but is **not atomic**: PX4 could
   still arm between that check and the upload. After an upload has started,
   any failure says so: the simulator's stored mission may already have been
   replaced.

It never arms, starts the mission, commands a transition, changes mode or sets
a parameter. PASS means PX4 accepted the mission and returned the same items,
including TAKEOFF / TRANSITION_TO_FW / TRANSITION_TO_MC / LAND, within the
read-back tolerances. It says nothing about flying the mission.

Battery is intentionally not checked: nothing is armed, and the X500 preflight
gate (which carries X500 battery placeholders) is not reused, to keep platform
assumptions separate. Add a Fighter battery gate before any script that arms.

Limits of the endpoint guard: a loopback address does not prove the vehicle is
simulated. Never bridge a real autopilot, radio or MAVLink router onto this
port. Adding a real-aircraft connection path is an owner decision and is not
implemented.

Every aircraft number used here is a Fighter **model input / placeholder**
(``FighterModelInputs``, ``SurveyLimits``) until issue #2 measurements exist.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from fighter_vtol.mission.mission_items import HomePosition, build_mission_items
from fighter_vtol.mission.px4_limits import (
    VTOL_PX4_LIMIT_PARAMS,
    VtolPx4LimitReport,
    VtolPx4LimitsRefused,
    require_vtol_px4_limits_consistent,
)
from fighter_vtol.mission.survey_plan import (
    FighterModelInputs,
    SurveyArea,
    SurveyLimits,
    SurveyPlan,
    SurveyPlanError,
    plan_survey,
)
from fighter_vtol.mission.upload import (
    VtolReadbackError,
    VtolUploadRefused,
    upload_and_verify_vtol_raw,
)
from shared.autonomy.sitl import SitlMissionConfig, load_sitl_config
from simulation.mavsdk.smoke_mission import _wait_for_connection, _wait_for_health

_AREA_KEYS = {field.name for field in dataclasses.fields(SurveyArea)}


class VtolSitlRefused(RuntimeError):
    """The vehicle state does not allow an upload; nothing was sent."""

    def __init__(self, reasons: list[str]) -> None:
        self.reasons = tuple(reasons)
        super().__init__("; ".join(reasons))


@dataclasses.dataclass(frozen=True)
class VtolUploadCheckResult:
    """What a passing run established (for printing and future run records)."""

    home: HomePosition
    item_count: int
    px4_values: Mapping[str, object]


def load_survey_area(path: str | Path) -> SurveyArea:
    """Read ``{"survey_area": {...}}`` with exactly the :class:`SurveyArea` fields.

    Unknown or missing keys, booleans and non-numbers are errors; the area is
    then validated by :meth:`SurveyArea.validate`.
    """

    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or set(payload) != {"survey_area"}:
        raise ValueError('Survey file must be an object with only a "survey_area" object')
    raw = payload["survey_area"]
    if not isinstance(raw, dict) or set(raw) != _AREA_KEYS:
        raise ValueError(f'"survey_area" must have exactly the keys {sorted(_AREA_KEYS)}')
    for key, value in raw.items():
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise ValueError(f'"survey_area.{key}" must be a number')
    area = SurveyArea(**{key: float(value) for key, value in raw.items()})
    area.validate()
    return area


def describe_plan(plan: SurveyPlan) -> list[str]:
    """One line per plan item in the local frame (metres from home)."""

    lines = [
        f"turn radius {plan.turn_radius_m:.1f} m (model input), "
        f"line order {list(plan.line_order)}, interleave {plan.line_interleave}"
    ]
    for index, item in enumerate(plan.items):
        lines.append(
            f"{index:3d} {item.phase.value:<17} N {item.north_m:8.1f} E {item.east_m:8.1f} "
            f"alt {item.altitude_m:5.1f}  {item.role}"
        )
    return lines


async def _first_value(stream_factory: Callable[[], Any], name: str, timeout_s: float) -> object:
    async def first() -> object:
        async for value in stream_factory():
            return value
        raise VtolSitlRefused([f"{name} telemetry stream ended without a value"])

    try:
        return await asyncio.wait_for(first(), timeout=timeout_s)
    except TimeoutError as exc:
        raise VtolSitlRefused([f"no {name} telemetry within {timeout_s:g} s"]) from exc


async def require_disarmed_on_ground(drone: Any, timeout_s: float) -> None:
    """Refuse unless PX4 reports ``armed`` False and ``in_air`` False.

    Anything other than the boolean ``False`` (``True``, ``None``, a number)
    refuses: an unclear state is not a safe state for replacing a mission.
    """

    armed = await _first_value(drone.telemetry.armed, "armed", timeout_s)
    in_air = await _first_value(drone.telemetry.in_air, "in_air", timeout_s)
    reasons = []
    if armed is not False:
        reasons.append(f"PX4 armed reads {armed!r}; upload only while disarmed")
    if in_air is not False:
        reasons.append(f"PX4 in_air reads {in_air!r}; upload only on the ground")
    if reasons:
        raise VtolSitlRefused(reasons)


async def read_home(drone: Any, timeout_s: float) -> HomePosition:
    async def wait() -> HomePosition:
        async for home in drone.telemetry.home():
            return HomePosition(float(home.latitude_deg), float(home.longitude_deg))
        raise VtolSitlRefused(["home telemetry stream ended before a home position"])

    home = await asyncio.wait_for(wait(), timeout=timeout_s)
    home.validate()
    return home


async def read_vtol_px4_params(drone: Any, timeout_s: float) -> dict[str, object]:
    """Read each parameter once. A failed read is stored as its error text (refuses later)."""

    values: dict[str, object] = {}
    for name, kind in VTOL_PX4_LIMIT_PARAMS.items():
        getter = drone.param.get_param_int if kind == "int" else drone.param.get_param_float
        try:
            values[name] = await asyncio.wait_for(getter(name), timeout_s)
        except TimeoutError:
            values[name] = f"no reply within {timeout_s:g} s"
        except Exception as exc:  # MAVSDK ParamError and transport errors
            values[name] = f"read failed ({type(exc).__name__}: {exc})"
    return values


async def run_vtol_upload_check(
    config: SitlMissionConfig,
    area: SurveyArea,
    model: FighterModelInputs | None = None,
    limits: SurveyLimits | None = None,
    *,
    drone: Any | None = None,
    mission_raw_module: Any | None = None,
    out: Callable[[str], None] = print,
) -> VtolUploadCheckResult:
    """Run steps 1-6 of the module docstring; raise on the first refusal.

    ``drone`` and ``mission_raw_module`` are for tests. When omitted, MAVSDK is
    imported here (so unit tests do not need it) and a new ``System`` is used.
    """

    config.validate()  # refuses non-loopback, wildcard and serial endpoints first
    model = model or FighterModelInputs()
    limits = limits or SurveyLimits()
    plan = plan_survey(area, model, limits)  # SurveyPlanError before any connection

    if drone is None or mission_raw_module is None:
        from mavsdk import System
        from mavsdk import mission_raw as mavsdk_mission_raw

        drone = drone or System()
        mission_raw_module = mission_raw_module or mavsdk_mission_raw

    out(f"Connecting to PX4 SITL at {config.system_address} ...")
    await drone.connect(system_address=config.system_address)
    await _wait_for_connection(drone, config.connection_timeout_s)
    await _wait_for_health(drone, config.health_timeout_s)
    home = await read_home(drone, config.health_timeout_s)
    out(f"Home {home.latitude_deg:.7f}, {home.longitude_deg:.7f}")
    await require_disarmed_on_ground(drone, config.health_timeout_s)

    values = await read_vtol_px4_params(drone, config.health_timeout_s)
    report: VtolPx4LimitReport = require_vtol_px4_limits_consistent(values, plan, model, limits)
    out("PX4 parameters read (read-only): " + json.dumps(dict(report.values), sort_keys=True))

    specs = build_mission_items(plan, home, limits)
    # Again immediately before the upload (audit 2026-12-21): the first check
    # came before the parameter reads. Narrows the window; not atomic.
    await require_disarmed_on_ground(drone, config.health_timeout_s)
    out("Disarmed and on the ground (re-checked); uploading ...")
    try:
        count = await upload_and_verify_vtol_raw(drone, specs, home, mission_raw_module)
    except VtolUploadRefused:
        raise  # refused before anything was sent
    except BaseException:
        out(MISSION_MAY_HAVE_CHANGED)
        raise
    out(
        f"PASS: {count} VTOL mission items (raw MAVLink) uploaded and read back unchanged, "
        f"including both transitions (mission not started)."
    )
    return VtolUploadCheckResult(home=home, item_count=count, px4_values=dict(report.values))


MISSION_MAY_HAVE_CHANGED = (
    "WARNING: the upload was started, so PX4's stored mission may already have been "
    "replaced and may match neither the plan nor what it held before. Do not start it; "
    "re-run this check or clear the mission in QGroundControl."
)


_REFUSALS = (
    SurveyPlanError,
    VtolSitlRefused,
    VtolPx4LimitsRefused,
    VtolUploadRefused,
    VtolReadbackError,
)


def refusal_lines(error: BaseException) -> list[str]:
    """Human-readable lines for a known refusal (one per reason)."""

    reasons = getattr(error, "reasons", None) or getattr(error, "mismatches", None)
    if isinstance(error, VtolReadbackError):
        # The upload happened; only the read-back disagreed.
        lines = [
            f"REFUSED ({type(error).__name__}): read-back differs from the plan.",
            MISSION_MAY_HAVE_CHANGED,
        ]
    else:
        lines = [f"REFUSED ({type(error).__name__}): nothing further was sent."]
    lines.extend(f"  - {reason}" for reason in (reasons or (str(error),)))
    values = getattr(error, "values", None)
    if isinstance(error, VtolPx4LimitsRefused) and values is not None:
        lines.append("  PX4 values read: " + json.dumps(dict(values), sort_keys=True, default=str))
    return lines


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    here = Path(__file__).parent
    parser = argparse.ArgumentParser(
        description="Fighter VTOL SITL survey upload/read-back check (simulation only)"
    )
    parser.add_argument("--config", type=Path, default=here / "sitl_config.json")
    parser.add_argument("--survey", type=Path, default=here / "fighter_vtol_survey_sitl.json")
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="print the planned items and stop without connecting",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_sitl_config(args.config)  # loopback guard before anything else
    area = load_survey_area(args.survey)
    try:
        if args.plan_only:
            for line in describe_plan(plan_survey(area)):
                print(line)
            print("PLAN ONLY: no connection opened, nothing uploaded.")
            return 0
        asyncio.run(run_vtol_upload_check(config, area))
    except _REFUSALS as error:
        for line in refusal_lines(error):
            print(line)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
