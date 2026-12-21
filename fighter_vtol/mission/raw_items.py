"""Encode checked VTOL mission specs as raw MAVLink ``MISSION_ITEM_INT`` items.

Why this exists (laptop SITL, 2026-12-21, ``docs/SITL_VALIDATION_2026-12-21_LAPTOP.md``)
-------------------------------------------------------------------------------------
Uploading the Fighter survey through MAVSDK's ``Mission`` plugin failed with
``INVALID_ARGUMENT``. Source review (not yet reproduced) explains it:

* MAVSDK 3.17.2 (``src/mavsdk/plugins/mission/mission_impl.cpp``) encodes a
  ``TransitionToFw``/``TransitionToMc`` vehicle action as ``MAV_CMD_DO_VTOL_TRANSITION``
  in ``MAV_FRAME_MISSION`` but still fills ``x``/``y``/``z`` with the item's
  latitude, longitude and altitude.
* PX4 ``6041c961`` (``src/modules/mavlink/mavlink_command_params.hpp``) only
  accepts param1 (target state) and param2 on a ``DO_VTOL_TRANSITION`` mission
  item. For ``MISSION_ITEM_INT`` an unused ``x``/``y`` must be ``INT32_MAX`` or
  ``INT32_MIN`` and an unused ``z`` NaN or 0, so it answers
  ``MAV_MISSION_INVALID_PARAM5_X``, which MAVSDK reports as ``INVALID_ARGUMENT``.

This module builds the items itself, for MAVSDK's ``MissionRaw`` plugin, so the
transition items carry only what PX4 accepts. Everything else follows what
MAVSDK 3.17.2 sent for the same mission, so only the rejected fields change:

======================  =======================================================
Spec action             MAVLink items (frame)
======================  =======================================================
TAKEOFF                 ``NAV_TAKEOFF`` at the spec position (GLOBAL_RELATIVE_ALT_INT)
TRANSITION_TO_FW / _MC  ``NAV_WAYPOINT`` at the spec position, then
                        ``DO_VTOL_TRANSITION`` (MISSION frame; p1 = 4 FW / 3 MC,
                        p2 = 0; x/y = INT32_MAX; z = NaN)
NONE                    ``NAV_WAYPOINT`` (hold 0 s / 0.5 s, acceptance 3 m / 1 m
                        for fly-through / stop, as MAVSDK)
LAND                    ``NAV_LAND`` at the spec position, z = 0
======================  =======================================================

Differences from MAVSDK, on purpose: no ``NAV_WAYPOINT`` at 0 m is put before
``NAV_LAND`` (MAVSDK adds one; ``NAV_LAND`` has its own position).
``NAV_TAKEOFF``/``NAV_LAND`` are kept rather than ``NAV_VTOL_TAKEOFF``/``NAV_VTOL_LAND``
because the plan transitions explicitly; whether PX4's mission feasibility
check accepts that for a VTOL is **not verified** (first SITL run shows it).

Pure: no MAVSDK import, no vehicle access. Unit-tested only. PX4 keeps
transitions, fixed-wing guidance, geofence, failsafes, RTL and pilot override.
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

# MAVLink common.xml values.
MAV_FRAME_MISSION = 2
MAV_FRAME_GLOBAL_RELATIVE_ALT_INT = 6
MAV_CMD_NAV_WAYPOINT = 16
MAV_CMD_NAV_LAND = 21
MAV_CMD_NAV_TAKEOFF = 22
MAV_CMD_DO_VTOL_TRANSITION = 3000
MAV_VTOL_STATE_MC = 3
MAV_VTOL_STATE_FW = 4
MAV_MISSION_TYPE_MISSION = 0
# "Not used" for an int32 x/y field (MAVLink spec; PX4 also accepts INT32_MIN).
INT32_UNUSED = 2**31 - 1

# MAVSDK 3.17.2 defaults for a waypoint without an explicit value.
_HOLD_STOP_S = 0.5
_ACCEPT_FLY_THROUGH_M = 3.0
_ACCEPT_STOP_M = 1.0

NAN = float("nan")


@dataclass(frozen=True)
class RawItem:
    """One ``MISSION_ITEM_INT`` (field names as MAVSDK ``mission_raw.MissionItem``)."""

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
    mission_type: int = MAV_MISSION_TYPE_MISSION
    source_index: int = -1  # index of the spec this item came from (not sent)


def _lat_lon_int(spec: MissionItemSpec) -> tuple[int, int]:
    return int(round(spec.latitude_deg * 1e7)), int(round(spec.longitude_deg * 1e7))


def build_raw_items(specs: Sequence[MissionItemSpec]) -> tuple[RawItem, ...]:
    """Encode ``specs`` (already checked by ``check_spec_sequence``) as raw items."""

    rows: list[dict[str, Any]] = []

    def add(index: int, **fields: Any) -> None:
        rows.append({"source_index": index, **fields})

    for index, spec in enumerate(specs):
        x, y = _lat_lon_int(spec)
        position = {"frame": MAV_FRAME_GLOBAL_RELATIVE_ALT_INT, "x": x, "y": y}
        action = spec.vehicle_action
        if action is VehicleAction.TAKEOFF:
            add(index, command=MAV_CMD_NAV_TAKEOFF, param1=NAN, param2=NAN, param3=NAN,
                param4=NAN, z=spec.relative_altitude_m, **position)
        elif action is VehicleAction.LAND:
            add(index, command=MAV_CMD_NAV_LAND, param1=NAN, param2=NAN, param3=NAN,
                param4=NAN, z=0.0, **position)
        elif action in (VehicleAction.NONE, VehicleAction.TRANSITION_TO_FW,
                        VehicleAction.TRANSITION_TO_MC):
            through = spec.is_fly_through
            add(index, command=MAV_CMD_NAV_WAYPOINT,
                param1=0.0 if through else _HOLD_STOP_S,
                param2=_ACCEPT_FLY_THROUGH_M if through else _ACCEPT_STOP_M,
                param3=0.0, param4=NAN, z=spec.relative_altitude_m, **position)
            if action is not VehicleAction.NONE:
                state = MAV_VTOL_STATE_FW if action is VehicleAction.TRANSITION_TO_FW else (
                    MAV_VTOL_STATE_MC
                )
                add(index, command=MAV_CMD_DO_VTOL_TRANSITION, frame=MAV_FRAME_MISSION,
                    param1=float(state), param2=0.0, param3=NAN, param4=NAN,
                    x=INT32_UNUSED, y=INT32_UNUSED, z=NAN)
        else:  # pragma: no cover - VehicleAction is a closed enum
            raise ValueError(f"unsupported vehicle action {action}")

    return tuple(
        RawItem(seq=seq, current=1 if seq == 0 else 0, autocontinue=1, **row)
        for seq, row in enumerate(rows)
    )


def to_mavsdk_raw_items(items: Sequence[RawItem], mission_raw_module: Any) -> list[Any]:
    """``mission_raw.MissionItem`` objects in the positional order MAVSDK 3.x defines."""

    cls = mission_raw_module.MissionItem
    return [
        cls(i.seq, i.frame, i.command, i.current, i.autocontinue, i.param1, i.param2,
            i.param3, i.param4, i.x, i.y, i.z, i.mission_type)
        for i in items
    ]


def _number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TypeError("not a number")
    return float(value)


def compare_raw_readback(
    planned: Sequence[RawItem],
    downloaded: Sequence[Any],
    home: HomePosition,
    horizontal_m: float = 0.10,
    altitude_m: float = 0.05,
) -> list[str]:
    """Every difference that matters between planned and downloaded raw items.

    Compared: count, order, command and frame of every item; position (x/y as
    1e-7 degrees, within ``horizontal_m``) and altitude (within ``altitude_m``)
    of position items; the waypoint hold time (fly-through vs stop); and the
    target state of each transition. Not compared: other params, which PX4 may
    normalise when it stores and returns them (unobserved). Malformed values
    are mismatches; nothing is assumed equal.
    """

    mismatches: list[str] = []
    if len(downloaded) != len(planned):
        mismatches.append(f"downloaded {len(downloaded)} raw items; uploaded {len(planned)}")
    for index, (want, got) in enumerate(zip(planned, downloaded, strict=False)):
        try:
            command = int(_number(got.command))
            frame = int(_number(got.frame))
            p1 = _number(got.param1)
            x, y, z = _number(got.x), _number(got.y), _number(got.z)
        except (AttributeError, TypeError, ValueError):
            mismatches.append(f"raw item {index} is missing a required field")
            continue
        if command != want.command:
            mismatches.append(f"raw item {index} command {command}; planned {want.command}")
            continue
        if frame != want.frame:
            mismatches.append(f"raw item {index} frame {frame}; planned {want.frame}")
        if want.command == MAV_CMD_DO_VTOL_TRANSITION:
            if not math.isfinite(p1) or round(p1) != round(want.param1):
                mismatches.append(
                    f"raw item {index} transition state {p1!r}; planned {want.param1:g}"
                )
            continue
        if not all(math.isfinite(v) for v in (x, y, z)):
            mismatches.append(f"raw item {index} has non-finite position values")
            continue
        want_n, want_e = global_to_local(home, want.x / 1e7, want.y / 1e7)
        got_n, got_e = global_to_local(home, x / 1e7, y / 1e7)
        horizontal = math.hypot(got_n - want_n, got_e - want_e)
        if horizontal > horizontal_m:
            mismatches.append(f"raw item {index} position differs by {horizontal:.2f} m")
        if abs(z - want.z) > altitude_m:
            mismatches.append(f"raw item {index} altitude {z:.2f} m; planned {want.z:.2f} m")
        if want.command == MAV_CMD_NAV_WAYPOINT and (
            not math.isfinite(p1) or abs(p1 - want.param1) > 1e-3
        ):
            mismatches.append(f"raw item {index} hold time {p1!r} s; planned {want.param1:g} s")
    return mismatches
