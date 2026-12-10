"""Read-only check that a Fighter survey plan does not contradict PX4's VTOL settings.

Gap it closes
-------------
:mod:`fighter_vtol.mission.survey_plan` plans turns, transitions and distances
from :class:`FighterModelInputs` and :class:`SurveyLimits`, which are model
inputs and advisory limits. Nothing compared them with the PX4 parameters that
actually govern the flight. Two contradictions matter most:

* :mod:`fighter_vtol.mission.upload` leaves mission speed unset, so PX4 flies
  its own trim airspeed (``FW_AIRSPD_TRIM``), not the planner's cruise value.
  If trim is faster than the planning airspeed, every planned turn is tighter
  than the aircraft can fly at the planning bank, and the line lead-ins, the
  180-degree turns and the turn-radius padding against the geofence are all
  too small.
* A companion distance or ceiling looser than PX4's own geofence, a disabled
  fence, or a PX4 return altitude above the vertical fence would let the
  companion accept a plan PX4 is set to interrupt, or make PX4's return fly
  into its own fence (owner decision 2026-11-12, recorded for the X500).

This module compares already-read parameter values with a checked plan and
refuses (never adjusts) on any contradiction. It is a pure function: it reads
nothing from a vehicle, opens no connection and sets no parameter. A future
SITL entry point reads the parameters and passes them in.

Rules (implementation choices, not owner requirements)
------------------------------------------------------
- Every parameter in :data:`VTOL_PX4_LIMIT_PARAMS` must be present and a
  finite number. Missing, unreadable (an error string), non-numeric or
  out-of-range values refuse; they never pass.
- ``VT_TYPE`` must be 2 (standard VTOL). The Fighter is a 4+1
  lift-and-cruise aircraft; any other type means the plan's transition model
  does not describe the configured airframe.
- ``FW_AIRSPD_MIN <= FW_AIRSPD_TRIM <= FW_AIRSPD_MAX``, all > 0, or PX4's
  own airspeed settings are inconsistent. The planning airspeed must lie in
  ``[FW_AIRSPD_MIN, FW_AIRSPD_MAX]``.
- Trim against the plan: the coordinated-turn radius at ``FW_AIRSPD_TRIM`` and
  the planning bank must not exceed the plan's turn radius. Equivalent to
  requiring trim at or below the planning airspeed.
- ``FW_R_LIM`` (deg, in (0, 90)): the planning bank must be at or below it.
- ``NAV_LOITER_RAD`` (m; sign is the loiter direction, so ``abs`` is used,
  must be non-zero): a Hold loiter centred on the farthest fixed-wing point,
  and that point padded by the turn radius, must both stay inside an enabled
  ``GF_MAX_HOR_DIST``. Assumes PX4 Hold loiters around the current position,
  as documented; not observed in VTOL SITL.
- ``GF_MAX_HOR_DIST`` / ``GF_MAX_VER_DIST`` (m): enabled (> 0) and at or above
  the companion distance limit / altitude ceiling. ``0`` means PX4 does not
  enforce that limit and is a **refusal** (same rule as the X500 check, owner
  decision 2026-11-06).
- ``GF_ACTION`` must be Hold (2), Return (3) or Land (5), as for the X500.
  How each action behaves on a VTOL in fixed-wing flight is not verified here.
- ``RTL_RETURN_ALT`` (m, >= 0): at or below an enabled ``GF_MAX_VER_DIST``
  (worst case; the ``RTL_CONE_ANG`` reduction near home is not modelled), and
  at or above the planner's fixed-wing floor ``min_fixed_wing_altitude_m``,
  because a VTOL in fixed-wing flight returns at that altitude. The cone can
  lower the return further near home; that is not checked.
- ``VT_B_DEC_MSS`` (m/s^2, > 0): the planned back-transition distance must be
  at least ``FW_AIRSPD_TRIM**2 / (2 * VT_B_DEC_MSS)``, the still-air stopping
  distance at the documented deceleration. This is a lower bound from a
  constant-deceleration approximation, not PX4's transition logic.

Not checked: the forward-transition distance (it depends on lift-motor thrust
and acceleration, which no single parameter states), ``VT_ARSP_TRANS``,
transition timeouts, wind (ground speed in a turn), terrain, battery and
weight-ratio airspeed scaling. Passing means only that the plan does not
contradict these settings, not that the settings suit this airframe.

Evidence status
---------------
Unit-tested with hand-written parameter dictionaries only. Parameter names,
units and ``GF_ACTION`` / ``VT_TYPE`` meanings are from PX4 documentation as
known to this change (also listed in PR #46's research table) and were **not**
checked against a PX4 build or read from a VTOL SITL vehicle. A renamed or
missing parameter refuses rather than passes. No Fighter hardware exists in
this repository; every number here is a model input or a PX4 value supplied by
the caller.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

from fighter_vtol.mission.survey_plan import (
    GRAVITY_M_S2,
    FighterModelInputs,
    Phase,
    SurveyLimits,
    SurveyPlan,
)

# PX4 parameter name -> MAVSDK value type ("float" or "int"), for a future reader.
VTOL_PX4_LIMIT_PARAMS: dict[str, str] = {
    "VT_TYPE": "int",
    "FW_AIRSPD_MIN": "float",
    "FW_AIRSPD_TRIM": "float",
    "FW_AIRSPD_MAX": "float",
    "FW_R_LIM": "float",
    "NAV_LOITER_RAD": "float",
    "VT_B_DEC_MSS": "float",
    "GF_MAX_HOR_DIST": "float",
    "GF_MAX_VER_DIST": "float",
    "GF_ACTION": "int",
    "RTL_RETURN_ALT": "float",
}

VT_TYPE_STANDARD = 2  # PX4 documentation: 0 tailsitter, 1 tiltrotor, 2 standard.

GF_ACTION_NAMES: dict[int, str] = {
    0: "None",
    1: "Warning",
    2: "Hold",
    3: "Return",
    4: "Terminate",
    5: "Land",
}
GF_ACTIONS_ACCEPTED: frozenset[int] = frozenset({2, 3, 5})

_TOLERANCE = 1e-6


class VtolPx4LimitsRefused(RuntimeError):
    """The plan contradicts PX4's settings; do not upload it."""

    def __init__(self, reasons: tuple[str, ...], values: Mapping[str, object]) -> None:
        self.reasons = tuple(reasons)
        self.values = dict(values)
        super().__init__("; ".join(self.reasons))


@dataclass(frozen=True)
class VtolPx4LimitReport:
    """Result of one check. ``values`` is a copy of what the caller supplied."""

    values: dict[str, object]
    refusals: tuple[str, ...]

    @property
    def consistent(self) -> bool:
        return not self.refusals


def _number(values: Mapping[str, object], name: str, refusals: list[str]) -> float | None:
    value = values.get(name)
    if isinstance(value, bool) or not isinstance(value, int | float):
        detail = f": {value}" if isinstance(value, str) else ""
        refusals.append(f"PX4 {name} not read as a number{detail}")
        return None
    number = float(value)
    if not math.isfinite(number):
        refusals.append(f"PX4 {name} is not finite ({value!r})")
        return None
    return number


def _integer(values: Mapping[str, object], name: str, refusals: list[str]) -> int | None:
    value = values.get(name)
    if isinstance(value, bool) or not isinstance(value, int):
        detail = f": {value}" if isinstance(value, str) else ""
        refusals.append(f"PX4 {name} not read as an integer{detail}")
        return None
    return value


def _turn_radius(speed_m_s: float, bank_deg: float) -> float:
    return speed_m_s**2 / (GRAVITY_M_S2 * math.tan(math.radians(bank_deg)))


def _enabled_fence(
    values: Mapping[str, object],
    name: str,
    companion: float,
    what: str,
    refusals: list[str],
) -> float | None:
    """Return the fence value if it is enabled and not looser than the companion."""

    px4 = _number(values, name, refusals)
    if px4 is None:
        return None
    if px4 < 0.0:
        refusals.append(f"PX4 {name} is negative ({px4:g})")
        return None
    if px4 == 0.0:
        refusals.append(
            f"PX4 {name} = 0: PX4 does not enforce the {what} ({companion:g} m); "
            f"set a PX4 geofence at or above it"
        )
        return None
    if companion > px4 + _TOLERANCE:
        refusals.append(f"companion {what} {companion:g} m is looser than PX4 {name} {px4:g} m")
    return px4


def vtol_px4_limit_findings(
    values: Mapping[str, object],
    plan: SurveyPlan,
    model: FighterModelInputs | None = None,
    limits: SurveyLimits | None = None,
) -> VtolPx4LimitReport:
    """Compare a checked survey plan and its inputs with PX4 values. Pure function.

    ``model`` and ``limits`` must be the ones the plan was made with (defaults
    match :func:`~fighter_vtol.mission.survey_plan.plan_survey`).
    """

    model = model or FighterModelInputs()
    limits = limits or SurveyLimits()
    model.validate()
    limits.validate()
    refusals: list[str] = []

    if not math.isclose(plan.turn_radius_m, model.min_turn_radius_m, rel_tol=1e-9):
        refusals.append(
            f"plan turn radius {plan.turn_radius_m:.1f} m does not match the model inputs "
            f"({model.min_turn_radius_m:.1f} m): check the plan with the inputs it was made with"
        )

    vt_type = _integer(values, "VT_TYPE", refusals)
    if vt_type is not None and vt_type != VT_TYPE_STANDARD:
        refusals.append(
            f"PX4 VT_TYPE = {vt_type}, expected {VT_TYPE_STANDARD} (standard VTOL): the plan "
            f"models a 4+1 lift-and-cruise aircraft"
        )

    trim = _check_airspeeds(values, model, plan, refusals)
    _check_roll_limit(values, model, refusals)

    fixed_wing = [item for item in plan.items if item.phase is Phase.FW_WAYPOINT]
    farthest = max((math.hypot(i.north_m, i.east_m) for i in fixed_wing), default=0.0)
    highest = max((item.altitude_m for item in plan.items), default=0.0)

    loiter = _number(values, "NAV_LOITER_RAD", refusals)
    if loiter is not None and loiter == 0.0:
        refusals.append("PX4 NAV_LOITER_RAD is 0")
        loiter = None

    hor = _enabled_fence(
        values,
        "GF_MAX_HOR_DIST",
        limits.max_distance_from_home_m,
        "distance-from-home limit",
        refusals,
    )
    if hor is not None:
        for what, pad in (("turn radius", plan.turn_radius_m), ("NAV_LOITER_RAD", loiter)):
            if pad is None:
                continue
            reach = farthest + abs(pad)
            if reach > hor + _TOLERANCE:
                refusals.append(
                    f"farthest fixed-wing point {farthest:.1f} m plus {what} {abs(pad):.1f} m "
                    f"reaches {reach:.1f} m, beyond PX4 GF_MAX_HOR_DIST {hor:g} m"
                )

    ver = _enabled_fence(
        values, "GF_MAX_VER_DIST", limits.max_altitude_m, "altitude ceiling", refusals
    )
    if ver is not None and highest > ver + _TOLERANCE:
        refusals.append(
            f"highest planned altitude {highest:g} m is above PX4 GF_MAX_VER_DIST {ver:g} m"
        )

    action = _integer(values, "GF_ACTION", refusals)
    if action is not None and action not in GF_ACTIONS_ACCEPTED:
        meaning = GF_ACTION_NAMES.get(action, "unknown value")
        refusals.append(
            f"PX4 GF_ACTION = {action} ({meaning}): accepted breach actions are "
            + ", ".join(f"{GF_ACTION_NAMES[a]} ({a})" for a in sorted(GF_ACTIONS_ACCEPTED))
        )

    rtl = _number(values, "RTL_RETURN_ALT", refusals)
    if rtl is not None:
        if rtl < 0.0:
            refusals.append(f"PX4 RTL_RETURN_ALT is negative ({rtl:g})")
        else:
            if ver is not None and rtl > ver + _TOLERANCE:
                refusals.append(
                    f"PX4 RTL_RETURN_ALT {rtl:g} m is above PX4 GF_MAX_VER_DIST {ver:g} m: "
                    f"PX4's return would climb into its own vertical geofence"
                )
            if rtl + _TOLERANCE < limits.min_fixed_wing_altitude_m:
                refusals.append(
                    f"PX4 RTL_RETURN_ALT {rtl:g} m is below the planner's fixed-wing floor "
                    f"{limits.min_fixed_wing_altitude_m:g} m"
                )

    decel = _number(values, "VT_B_DEC_MSS", refusals)
    if decel is not None:
        if decel <= 0.0:
            refusals.append(f"PX4 VT_B_DEC_MSS is not positive ({decel:g})")
        elif trim is not None:
            needed = trim**2 / (2.0 * decel)
            if model.back_transition_distance_m + _TOLERANCE < needed:
                refusals.append(
                    f"planned back transition {model.back_transition_distance_m:g} m is shorter "
                    f"than {needed:.1f} m, the still-air stop from FW_AIRSPD_TRIM {trim:g} m/s "
                    f"at VT_B_DEC_MSS {decel:g} m/s^2"
                )

    return VtolPx4LimitReport(values=dict(values), refusals=tuple(refusals))


def _check_airspeeds(
    values: Mapping[str, object],
    model: FighterModelInputs,
    plan: SurveyPlan,
    refusals: list[str],
) -> float | None:
    """Check PX4 airspeed settings; return trim if it is usable for later rules."""

    low = _number(values, "FW_AIRSPD_MIN", refusals)
    trim = _number(values, "FW_AIRSPD_TRIM", refusals)
    high = _number(values, "FW_AIRSPD_MAX", refusals)
    if low is None or trim is None or high is None:
        return None
    if not 0.0 < low <= trim <= high:
        refusals.append(
            f"PX4 airspeeds are inconsistent: need 0 < FW_AIRSPD_MIN ({low:g}) <= "
            f"FW_AIRSPD_TRIM ({trim:g}) <= FW_AIRSPD_MAX ({high:g}) m/s"
        )
        return None
    cruise = model.cruise_airspeed_m_s
    if not low - _TOLERANCE <= cruise <= high + _TOLERANCE:
        refusals.append(
            f"planning airspeed {cruise:g} m/s is outside PX4 FW_AIRSPD_MIN..MAX "
            f"({low:g}..{high:g} m/s)"
        )
    trim_radius = _turn_radius(trim, model.planning_bank_deg)
    if trim_radius > plan.turn_radius_m + _TOLERANCE:
        refusals.append(
            f"PX4 flies FW_AIRSPD_TRIM {trim:g} m/s (mission speed is left unset), faster "
            f"than the planning airspeed {cruise:g} m/s: at {model.planning_bank_deg:g} deg "
            f"bank its turn radius {trim_radius:.1f} m exceeds the planned "
            f"{plan.turn_radius_m:.1f} m"
        )
    return trim


def _check_roll_limit(
    values: Mapping[str, object], model: FighterModelInputs, refusals: list[str]
) -> None:
    roll = _number(values, "FW_R_LIM", refusals)
    if roll is None:
        return
    if not 0.0 < roll < 90.0:
        refusals.append(f"PX4 FW_R_LIM outside (0, 90) deg ({roll:g})")
    elif model.planning_bank_deg > roll + _TOLERANCE:
        refusals.append(
            f"planning bank {model.planning_bank_deg:g} deg is above PX4 FW_R_LIM {roll:g} deg"
        )


def require_vtol_px4_limits_consistent(
    values: Mapping[str, object],
    plan: SurveyPlan,
    model: FighterModelInputs | None = None,
    limits: SurveyLimits | None = None,
) -> VtolPx4LimitReport:
    """Raise :class:`VtolPx4LimitsRefused` on any contradiction; else return the report."""

    report = vtol_px4_limit_findings(values, plan, model, limits)
    if report.refusals:
        raise VtolPx4LimitsRefused(report.refusals, report.values)
    return report
