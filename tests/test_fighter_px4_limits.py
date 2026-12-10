"""Fighter survey plan vs PX4 VTOL parameter check (fighter_vtol.mission.px4_limits)."""

from __future__ import annotations

import math

import pytest

from fighter_vtol.mission.px4_limits import (
    VTOL_PX4_LIMIT_PARAMS,
    VtolPx4LimitsRefused,
    require_vtol_px4_limits_consistent,
    vtol_px4_limit_findings,
)
from fighter_vtol.mission.survey_plan import (
    FighterModelInputs,
    Phase,
    SurveyArea,
    SurveyLimits,
    plan_survey,
)

MODEL = FighterModelInputs()  # 18 m/s, 30 deg bank: radius ~57.2 m (model inputs)
LIMITS = SurveyLimits()  # 1500 m from home, 120 m ceiling, 40 m fixed-wing floor
AREA = SurveyArea(
    start_north_m=400.0,
    start_east_m=-200.0,
    line_heading_deg=90.0,
    line_length_m=400.0,
    cross_track_width_m=300.0,
    line_spacing_m=60.0,
)
PLAN = plan_survey(AREA, MODEL, LIMITS)
FARTHEST = max(math.hypot(i.north_m, i.east_m) for i in PLAN.items if i.phase is Phase.FW_WAYPOINT)

# Hand-written test values (not from any aircraft): enabled fence, every rule met.
ENFORCED: dict[str, object] = {
    "VT_TYPE": 2,
    "FW_AIRSPD_MIN": 12.0,
    "FW_AIRSPD_TRIM": 16.0,
    "FW_AIRSPD_MAX": 22.0,
    "FW_R_LIM": 45.0,
    "NAV_LOITER_RAD": 80.0,
    "VT_B_DEC_MSS": 2.0,
    "GF_MAX_HOR_DIST": 1600.0,
    "GF_MAX_VER_DIST": 125.0,
    "GF_ACTION": 3,
    "RTL_RETURN_ALT": 60.0,
}
# PX4 documented defaults (PR #46 research table; not read from a PX4 build).
PX4_DEFAULTS: dict[str, object] = {
    "VT_TYPE": 0,
    "FW_AIRSPD_MIN": 10.0,
    "FW_AIRSPD_TRIM": 15.0,
    "FW_AIRSPD_MAX": 20.0,
    "FW_R_LIM": 50.0,
    "NAV_LOITER_RAD": 80.0,
    "VT_B_DEC_MSS": 2.0,
    "GF_MAX_HOR_DIST": 0.0,
    "GF_MAX_VER_DIST": 0.0,
    "GF_ACTION": 2,
    "RTL_RETURN_ALT": 60.0,
}


def findings(values=None, **overrides):
    return vtol_px4_limit_findings({**(values or ENFORCED), **overrides}, PLAN, MODEL, LIMITS)


def only_refusal(report, fragment: str) -> None:
    assert not report.consistent
    assert len(report.refusals) == 1, report.refusals
    assert fragment in report.refusals[0]


def test_consistent_settings_pass() -> None:
    report = findings()
    assert report.consistent and report.refusals == ()
    assert report.values == ENFORCED


def test_every_listed_parameter_is_used() -> None:
    assert set(VTOL_PX4_LIMIT_PARAMS) == set(ENFORCED)
    for name in VTOL_PX4_LIMIT_PARAMS:
        values = dict(ENFORCED)
        del values[name]
        report = findings(values)
        assert any(f"PX4 {name} not read as" in r for r in report.refusals), name


def test_documented_px4_defaults_refuse() -> None:
    report = findings(PX4_DEFAULTS)
    text = "; ".join(report.refusals)
    assert "VT_TYPE = 0" in text
    assert "GF_MAX_HOR_DIST = 0" in text and "GF_MAX_VER_DIST = 0" in text


@pytest.mark.parametrize("bad", ["no reply within 2 s", None, True, math.nan, math.inf])
def test_unreadable_or_non_finite_values_refuse(bad) -> None:
    report = findings(FW_R_LIM=bad)
    assert not report.consistent
    assert "PX4 FW_R_LIM" in report.refusals[0]


def test_float_where_integer_expected_refuses() -> None:
    only_refusal(findings(GF_ACTION=3.0), "GF_ACTION not read as an integer")


@pytest.mark.parametrize("vt_type", [0, 1, 3])
def test_non_standard_vtol_type_refuses(vt_type) -> None:
    only_refusal(findings(VT_TYPE=vt_type), f"VT_TYPE = {vt_type}, expected 2")


def test_trim_faster_than_planning_airspeed_refuses() -> None:
    # Mission speed is left unset on upload, so PX4 flies trim and turns wider.
    report = findings(FW_AIRSPD_TRIM=19.0)
    only_refusal(report, "FW_AIRSPD_TRIM 19 m/s")
    assert "exceeds the planned 57.2 m" in report.refusals[0]


def test_trim_equal_to_planning_airspeed_passes() -> None:
    assert findings(FW_AIRSPD_TRIM=MODEL.cruise_airspeed_m_s).consistent


@pytest.mark.parametrize(
    ("overrides", "fragment"),
    [
        ({"FW_AIRSPD_MAX": 17.0}, "planning airspeed 18 m/s is outside"),
        ({"FW_AIRSPD_MIN": 18.5, "FW_AIRSPD_TRIM": 19.0}, "outside PX4 FW_AIRSPD_MIN..MAX"),
    ],
)
def test_planning_airspeed_outside_px4_band_refuses(overrides, fragment) -> None:
    report = findings(**overrides)
    assert any(fragment in r for r in report.refusals), report.refusals


@pytest.mark.parametrize(
    "overrides",
    [
        {"FW_AIRSPD_MIN": 0.0},
        {"FW_AIRSPD_MIN": 17.0, "FW_AIRSPD_TRIM": 16.0},
        {"FW_AIRSPD_MAX": 15.0},
    ],
)
def test_inconsistent_px4_airspeeds_refuse(overrides) -> None:
    only_refusal(findings(**overrides), "PX4 airspeeds are inconsistent")


def test_planning_bank_above_roll_limit_refuses() -> None:
    only_refusal(findings(FW_R_LIM=25.0), "planning bank 30 deg is above PX4 FW_R_LIM 25 deg")
    assert findings(FW_R_LIM=30.0).consistent


@pytest.mark.parametrize("roll", [0.0, -10.0, 90.0])
def test_roll_limit_out_of_range_refuses(roll) -> None:
    only_refusal(findings(FW_R_LIM=roll), "FW_R_LIM outside (0, 90)")


def test_hold_loiter_at_farthest_point_must_stay_inside_fence() -> None:
    fence = FARTHEST + 79.0  # loiter circle of 80 m pokes 1 m outside
    limits = SurveyLimits(max_distance_from_home_m=fence)
    plan = plan_survey(AREA, MODEL, limits)
    report = vtol_px4_limit_findings({**ENFORCED, "GF_MAX_HOR_DIST": fence}, plan, MODEL, limits)
    only_refusal(report, "plus NAV_LOITER_RAD 80.0 m")


def test_negative_loiter_radius_is_a_direction_not_a_size() -> None:
    assert findings(NAV_LOITER_RAD=-80.0).consistent


def test_zero_loiter_radius_refuses() -> None:
    only_refusal(findings(NAV_LOITER_RAD=0.0), "NAV_LOITER_RAD is 0")


@pytest.mark.parametrize(
    ("overrides", "fragment"),
    [
        ({"GF_MAX_HOR_DIST": 0.0}, "GF_MAX_HOR_DIST = 0: PX4 does not enforce"),
        ({"GF_MAX_HOR_DIST": -5.0}, "GF_MAX_HOR_DIST is negative"),
        ({"GF_MAX_HOR_DIST": 1400.0}, "1500 m is looser than PX4 GF_MAX_HOR_DIST 1400 m"),
        ({"GF_MAX_VER_DIST": 110.0}, "120 m is looser than PX4 GF_MAX_VER_DIST 110 m"),
    ],
)
def test_geofence_disabled_or_tighter_than_companion_refuses(overrides, fragment) -> None:
    report = findings(**overrides)
    assert any(fragment in r for r in report.refusals), report.refusals


def test_vertical_fence_zero_skips_rtl_comparison_but_still_refuses() -> None:
    only_refusal(findings(GF_MAX_VER_DIST=0.0), "GF_MAX_VER_DIST = 0")


@pytest.mark.parametrize("action", [0, 1, 4, 9])
def test_geofence_action_that_does_not_stop_safely_refuses(action) -> None:
    only_refusal(findings(GF_ACTION=action), f"GF_ACTION = {action}")


@pytest.mark.parametrize("action", [2, 3, 5])
def test_accepted_geofence_actions_pass(action) -> None:
    assert findings(GF_ACTION=action).consistent


def test_rtl_above_vertical_fence_refuses() -> None:
    only_refusal(findings(RTL_RETURN_ALT=130.0), "would climb into its own vertical geofence")
    assert findings(RTL_RETURN_ALT=125.0).consistent


def test_rtl_below_fixed_wing_floor_refuses() -> None:
    only_refusal(findings(RTL_RETURN_ALT=30.0), "below the planner's fixed-wing floor 40 m")


def test_negative_rtl_refuses() -> None:
    only_refusal(findings(RTL_RETURN_ALT=-1.0), "RTL_RETURN_ALT is negative")


def test_back_transition_shorter_than_documented_stop_refuses() -> None:
    # 16 m/s at 0.5 m/s^2: 16^2 / (2 * 0.5) = 256 m > planned 200 m.
    only_refusal(findings(VT_B_DEC_MSS=0.5), "shorter than 256.0 m")
    assert findings(VT_B_DEC_MSS=0.64).consistent  # 200 m exactly


def test_non_positive_deceleration_refuses() -> None:
    only_refusal(findings(VT_B_DEC_MSS=0.0), "VT_B_DEC_MSS is not positive")


def test_plan_made_with_other_model_inputs_refuses() -> None:
    other = FighterModelInputs(cruise_airspeed_m_s=16.0)
    report = vtol_px4_limit_findings(ENFORCED, PLAN, other, LIMITS)
    assert any("does not match the model inputs" in r for r in report.refusals)


def test_invalid_model_inputs_raise_before_comparison() -> None:
    with pytest.raises(ValueError):
        vtol_px4_limit_findings(ENFORCED, PLAN, FighterModelInputs(planning_bank_deg=60.0))


def test_require_raises_with_reasons_and_values() -> None:
    with pytest.raises(VtolPx4LimitsRefused) as info:
        require_vtol_px4_limits_consistent(PX4_DEFAULTS, PLAN, MODEL, LIMITS)
    assert info.value.reasons and info.value.values == PX4_DEFAULTS
    report = require_vtol_px4_limits_consistent(ENFORCED, PLAN, MODEL, LIMITS)
    assert report.consistent


def test_check_does_not_mutate_inputs() -> None:
    values = dict(ENFORCED)
    report = vtol_px4_limit_findings(values, PLAN, MODEL, LIMITS)
    report.values["GF_ACTION"] = 0
    assert values == ENFORCED
