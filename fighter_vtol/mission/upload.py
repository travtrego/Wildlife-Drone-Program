"""Upload a Fighter VTOL mission and verify it by reading it back.

Gap it closes
-------------
:mod:`fighter_vtol.mission.mission_items` produces checked global mission-item
specs, but nothing turns them into a PX4 mission or checks that PX4 stored what
was planned. For a VTOL the vehicle action matters as much as the position: a
transition dropped or moved by the upload path would leave the aircraft in the
wrong flight mode for the next leg. This module uploads the specs through
MAVSDK, downloads the mission back and refuses (never repairs) any difference
in item count, order, position, altitude, fly-through flag or vehicle action.

It follows the X500 upload/read-back check (``x500/flight/waypoint_mission.py``)
but stays inside ``fighter_vtol/`` so platform assumptions are kept separate;
a shared version belongs in ``shared/`` only after SITL evidence exists for both
(shared-code rule in ``docs/ARCHITECTURE.md``).

Authority boundary
------------------
It uploads and downloads a mission only. It never arms, starts the mission,
commands a transition or changes mode; PX4 keeps transitions, fixed-wing
guidance, geofence, failsafes, RTL and pilot override. Callers must refuse
non-simulation endpoints before calling it (no entry point exists yet).

Not verified
------------
No PX4 VTOL SITL run backs this module. MAVSDK expands a ``vehicle_action`` into
extra MAVLink items on upload, and whether ``download_mission`` folds them back
into the same items for a VTOL mission, or reports them differently, is
unobserved. If it does not, the read-back fails and the mission is refused,
which is the safe outcome; the first SITL run will show which. Speed is left
unset (NaN) so PX4 uses its own fixed-wing cruise settings, and is not compared.
MAVSDK imports stay out of this module; the caller passes ``mavsdk.mission``.
Unit-tested with fake objects only.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from fighter_vtol.mission.mission_items import (
    HomePosition,
    MissionItemSpec,
    VehicleAction,
    global_to_local,
)


class VtolUploadRefused(ValueError):
    """The specs are not a VTOL mission this module will upload; nothing was sent."""

    def __init__(self, reasons: list[str]) -> None:
        self.reasons = tuple(reasons)
        super().__init__("; ".join(reasons))


class VtolReadbackError(RuntimeError):
    """PX4's stored mission differs from the planned one; do not start it."""

    def __init__(self, mismatches: list[str]) -> None:
        self.mismatches = tuple(mismatches)
        super().__init__("; ".join(mismatches))


@dataclass(frozen=True)
class VtolReadbackTolerances:
    """Read-back comparison limits. Same defaults as the X500 check.

    MAVLink mission items carry latitude/longitude as 1e-7 degree integers
    (about 1.1 cm), so 0.10 m horizontally leaves margin for that rounding.
    These are comparison tolerances, not navigation accuracy.
    """

    horizontal_m: float = 0.10
    altitude_m: float = 0.05


def check_spec_sequence(specs: Sequence[MissionItemSpec]) -> list[str]:
    """Reasons ``specs`` is not takeoff, forward transition, FW legs, back transition, land.

    ``build_mission_items`` already enforces this on plans; it is repeated here
    so hand-built or edited specs cannot reach an upload.
    """

    actions = [spec.vehicle_action for spec in specs]
    if len(actions) < 5:
        return [f"mission has {len(actions)} items; at least 5 are required"]
    reasons: list[str] = []
    head = (VehicleAction.TAKEOFF, VehicleAction.TRANSITION_TO_FW)
    tail = (VehicleAction.TRANSITION_TO_MC, VehicleAction.LAND)
    if tuple(actions[:2]) != head:
        reasons.append("mission must start with TAKEOFF then TRANSITION_TO_FW")
    if tuple(actions[-2:]) != tail:
        reasons.append("mission must end with TRANSITION_TO_MC then LAND")
    middle = actions[2:-2]
    if any(action is not VehicleAction.NONE for action in middle):
        reasons.append("only plain fixed-wing waypoints are allowed between the transitions")
    for index, spec in enumerate(specs):
        values = (spec.latitude_deg, spec.longitude_deg, spec.relative_altitude_m)
        if not all(isinstance(v, int | float) and math.isfinite(v) for v in values):
            reasons.append(f"item {index} has non-finite or non-numeric coordinates")
            break
    return reasons


def _action_name(value: Any) -> str | None:
    """Name of a MAVSDK enum member (or of our own enum), else ``None``."""

    name = getattr(value, "name", None)
    return name if isinstance(name, str) else None


def compare_vtol_readback(
    planned: Sequence[MissionItemSpec],
    downloaded: Sequence[Any],
    home: HomePosition,
    tolerances: VtolReadbackTolerances | None = None,
) -> list[str]:
    """Every difference between planned specs and downloaded MAVSDK-like items.

    Downloaded items need ``latitude_deg``, ``longitude_deg``,
    ``relative_altitude_m``, ``is_fly_through`` and ``vehicle_action`` (an enum
    whose member ``name`` matches :class:`VehicleAction`). Missing, malformed or
    non-finite values are mismatches; nothing is assumed equal.
    """

    tol = tolerances or VtolReadbackTolerances()
    mismatches: list[str] = []
    if len(downloaded) != len(planned):
        mismatches.append(f"downloaded {len(downloaded)} items; uploaded {len(planned)}")
    for index, (want, got) in enumerate(zip(planned, downloaded, strict=False)):
        try:
            lat = float(got.latitude_deg)
            lon = float(got.longitude_deg)
            alt = float(got.relative_altitude_m)
            fly_through = got.is_fly_through
            action = _action_name(got.vehicle_action)
        except (AttributeError, TypeError, ValueError):
            mismatches.append(f"item {index} is missing a required field")
            continue
        if not all(math.isfinite(v) for v in (lat, lon, alt)):
            mismatches.append(f"item {index} has non-finite values")
            continue
        want_n, want_e = global_to_local(home, want.latitude_deg, want.longitude_deg)
        got_n, got_e = global_to_local(home, lat, lon)
        horizontal = math.hypot(got_n - want_n, got_e - want_e)
        if horizontal > tol.horizontal_m:
            mismatches.append(f"item {index} position differs by {horizontal:.2f} m")
        if abs(alt - want.relative_altitude_m) > tol.altitude_m:
            mismatches.append(
                f"item {index} altitude {alt:.2f} m; planned {want.relative_altitude_m:.2f} m"
            )
        if fly_through is not want.is_fly_through:
            mismatches.append(
                f"item {index} fly-through {fly_through!r}; planned {want.is_fly_through!r}"
            )
        if action != want.vehicle_action.value:
            mismatches.append(
                f"item {index} vehicle action {action}; planned {want.vehicle_action.value}"
            )
    return mismatches


def to_mavsdk_vtol_plan(specs: Sequence[MissionItemSpec], mission_module: Any) -> Any:
    """Build a ``MissionPlan`` from ``mission_module`` (``mavsdk.mission`` in use).

    Speed and fields this layer does not control are left unset (NaN / no
    camera action). A vehicle action the module does not define is refused.
    """

    item_cls = mission_module.MissionItem
    actions = item_cls.VehicleAction
    missing = sorted(
        {s.vehicle_action.value for s in specs if not hasattr(actions, s.vehicle_action.value)}
    )
    if missing:
        raise VtolUploadRefused([f"mission module has no VehicleAction {name}" for name in missing])
    nan = float("nan")
    mavsdk_items = [
        item_cls(
            latitude_deg=spec.latitude_deg,
            longitude_deg=spec.longitude_deg,
            relative_altitude_m=spec.relative_altitude_m,
            speed_m_s=nan,
            is_fly_through=spec.is_fly_through,
            gimbal_pitch_deg=nan,
            gimbal_yaw_deg=nan,
            camera_action=item_cls.CameraAction.NONE,
            loiter_time_s=nan,
            camera_photo_interval_s=nan,
            acceptance_radius_m=nan,
            yaw_deg=nan,
            camera_photo_distance_m=nan,
            vehicle_action=getattr(actions, spec.vehicle_action.value),
        )
        for spec in specs
    ]
    return mission_module.MissionPlan(mavsdk_items)


async def upload_and_verify_vtol(
    drone: Any,
    specs: Sequence[MissionItemSpec],
    home: HomePosition,
    mission_module: Any,
    tolerances: VtolReadbackTolerances | None = None,
) -> int:
    """Upload ``specs``, download them back and raise on any difference.

    Raises :class:`VtolUploadRefused` before sending anything when the sequence
    or the mission module is wrong, and :class:`VtolReadbackError` when PX4's
    stored mission differs. Returns the number of verified items. Never arms,
    starts the mission or commands flight.
    """

    home.validate()
    reasons = check_spec_sequence(specs)
    if reasons:
        raise VtolUploadRefused(reasons)
    plan = to_mavsdk_vtol_plan(specs, mission_module)
    await drone.mission.upload_mission(plan)
    downloaded = await drone.mission.download_mission()
    items = list(getattr(downloaded, "mission_items", None) or [])
    mismatches = compare_vtol_readback(specs, items, home, tolerances)
    if mismatches:
        raise VtolReadbackError(mismatches)
    return len(specs)


async def upload_and_verify_vtol_raw(
    drone: Any,
    specs: Sequence[MissionItemSpec],
    home: HomePosition,
    mission_raw_module: Any,
    tolerances: VtolReadbackTolerances | None = None,
) -> int:
    """Upload ``specs`` as raw MAVLink items, download them back, raise on any difference.

    Same contract as :func:`upload_and_verify_vtol`, but through MAVSDK's
    ``MissionRaw`` plugin with items from
    :func:`fighter_vtol.mission.raw_items.build_raw_items`. Use this one with
    PX4 builds that validate mission-item params (``6041c961`` does): the
    ``Mission`` plugin's transition items are rejected there (see
    ``raw_items``). Returns the number of raw items verified. Never arms,
    starts the mission or commands flight.
    """

    from fighter_vtol.mission.raw_items import (
        build_raw_items,
        compare_raw_readback,
        to_mavsdk_raw_items,
    )

    home.validate()
    reasons = check_spec_sequence(specs)
    if reasons:
        raise VtolUploadRefused(reasons)
    if not hasattr(mission_raw_module, "MissionItem"):
        raise VtolUploadRefused(["mission_raw module has no MissionItem"])
    tol = tolerances or VtolReadbackTolerances()
    items = build_raw_items(specs)
    await drone.mission_raw.upload_mission(to_mavsdk_raw_items(items, mission_raw_module))
    downloaded = list(await drone.mission_raw.download_mission() or [])
    mismatches = compare_raw_readback(items, downloaded, home, tol.horizontal_m, tol.altitude_m)
    if mismatches:
        raise VtolReadbackError(mismatches)
    return len(items)
