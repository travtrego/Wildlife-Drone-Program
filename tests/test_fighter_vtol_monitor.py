"""Behavioral tests for the Fighter VTOL survey mission monitor.

Pure classification only: hand-written telemetry samples, no MAVSDK, no PX4.
Passing these tests is not SITL evidence.
"""

from __future__ import annotations

import dataclasses
from enum import Enum

import pytest

from fighter_vtol.mission.mission_items import HomePosition, build_mission_items
from fighter_vtol.mission.raw_items import MAV_CMD_DO_VTOL_TRANSITION, build_raw_items
from fighter_vtol.mission.survey_plan import SurveyArea, plan_survey
from fighter_vtol.mission.vtol_monitor import (
    EndReason,
    FlightPhase,
    MissionState,
    Recommendation,
    VtolMissionLayout,
    VtolMissionMonitor,
    VtolMissionSample,
    VtolMonitorSettings,
    fighter_sitl_monitor_settings,
)

# Synthetic layout: 0 takeoff, 1-2 hover, 3 forward transition, 4-6 survey,
# 7 back transition, 8 hover approach, 9 land.
LAYOUT = VtolMissionLayout(
    total_items=10, forward_transition_seq=3, back_transition_seq=7, land_seq=9
)
TOTAL = LAYOUT.total_items


def settings(**overrides) -> VtolMonitorSettings:
    values = dict(
        start_timeout_s=5.0,
        max_item_time_s=20.0,
        max_transition_time_s=10.0,
        max_mission_time_s=200.0,
        max_telemetry_age_s=5.0,
    )
    values.update(overrides)
    return VtolMonitorSettings(**values)


def sample(t, current, vtol="MC", mode="MISSION", armed=True, in_air=True, total=TOTAL):
    return VtolMissionSample(
        time_s=t,
        flight_mode=mode,
        armed=armed,
        in_air=in_air,
        vtol_state=vtol,
        current_item=current,
        total_items=total,
    )


def started(**overrides) -> VtolMissionMonitor:
    monitor = VtolMissionMonitor(LAYOUT, settings(**overrides))
    monitor.start(0.0)
    return monitor


# (time, item, vtol state, in_air) for a nominal flight, 1 Hz-ish samples.
NOMINAL = [
    (0.5, 0, "MC", False),
    (1.0, 0, "MC", True),
    (2.0, 1, "MC", True),
    (3.0, 2, "MC", True),
    (4.0, 3, "MC", True),
    (5.0, 3, "TRANSITION_TO_FW", True),
    (8.0, 3, "FW", True),
    (9.0, 4, "FW", True),
    (12.0, 5, "FW", True),
    (15.0, 6, "FW", True),
    (18.0, 7, "FW", True),
    (19.0, 7, "TRANSITION_TO_MC", True),
    (22.0, 8, "MC", True),
    (25.0, 9, "MC", True),
]


def fly(monitor, steps=NOMINAL):
    status = None
    for t, item, vtol, in_air in steps:
        status = monitor.update(sample(t, item, vtol, in_air=in_air))
        assert not status.is_terminal, (t, status)
    return status


# --- nominal path ----------------------------------------------------------


def test_nominal_survey_walks_every_phase_and_completes():
    monitor = started()
    phases = []
    for t, item, vtol, in_air in NOMINAL:
        phases.append(monitor.update(sample(t, item, vtol, in_air=in_air)).phase)
    assert phases[0] is FlightPhase.HOVER_TAKEOFF
    assert FlightPhase.FORWARD_TRANSITION in phases
    assert FlightPhase.FIXED_WING in phases
    assert FlightPhase.BACK_TRANSITION in phases
    assert phases[-1] is FlightPhase.HOVER_LANDING
    done = monitor.update(sample(26.0, 9, "MC", in_air=False))
    assert done.state is MissionState.COMPLETED
    assert done.phase is FlightPhase.LANDED
    assert done.recommendation is Recommendation.NONE


def test_completion_accepts_px4_disarm_and_progress_at_total():
    monitor = started()
    fly(monitor)
    done = monitor.update(sample(26.0, TOTAL, "MC", armed=False, in_air=False))
    assert done.state is MissionState.COMPLETED


def test_completed_is_sticky():
    monitor = started()
    fly(monitor)
    monitor.update(sample(26.0, 9, "MC", in_air=False))
    later = monitor.update(sample(27.0, 9, "MC", mode="POSCTL", in_air=False))
    assert later.state is MissionState.COMPLETED
    assert monitor.check(500.0).state is MissionState.COMPLETED


def test_tolerates_one_item_of_telemetry_lag_at_transitions():
    monitor = started()
    # Hover reported at the forward-transition item before the transition starts,
    # fixed-wing jumps straight in (transition sample missed), fixed-wing still at
    # the back-transition item, and TRANSITION_TO_MC once the landing item is current.
    steps = [
        (1.0, 0, "MC", True),
        (4.0, 3, "MC", True),
        (7.0, 4, "FW", True),
        (10.0, 7, "FW", True),
        (11.0, 8, "TRANSITION_TO_MC", True),
        (14.0, 9, "MC", True),
    ]
    status = fly(monitor, steps)
    assert status.phase is FlightPhase.HOVER_LANDING
    assert monitor.update(sample(16.0, 9, "MC", in_air=False)).state is MissionState.COMPLETED


# --- yield to pilot and PX4 -------------------------------------------------


@pytest.mark.parametrize("mode", ["POSCTL", "ALTCTL", "MANUAL", "STABILIZED", "ACRO"])
def test_pilot_mode_ends_with_no_recommendation_in_every_phase(mode):
    for t, item, vtol, _ in NOMINAL[1:]:
        monitor = started()
        fly(monitor, [s for s in NOMINAL if s[0] < t])
        status = monitor.update(sample(t, item, vtol, mode=mode))
        assert status.reason is EndReason.PILOT_TAKEOVER
        assert status.recommendation is Recommendation.NONE


@pytest.mark.parametrize("mode", ["RETURN_TO_LAUNCH", "LAND"])
def test_px4_recovery_mode_ends_with_no_recommendation(mode):
    monitor = started()
    fly(monitor, NOMINAL[:8])
    status = monitor.update(sample(10.0, 5, "FW", mode=mode))
    assert status.reason is EndReason.PX4_RECOVERY_MODE
    assert status.recommendation is Recommendation.NONE


def test_pilot_mode_wins_over_an_expired_deadline():
    monitor = started(max_item_time_s=5.0)
    fly(monitor, NOMINAL[:8])  # item 4 (FW) since t=9
    status = monitor.update(sample(16.0, 4, "FW", mode="POSCTL"))
    assert status.reason is EndReason.PILOT_TAKEOVER
    assert status.recommendation is Recommendation.NONE


def test_other_mode_before_completion_ends_mode_changed():
    monitor = started()
    fly(monitor, NOMINAL[:9])
    status = monitor.update(sample(13.0, 5, "FW", mode="HOLD"))
    assert status.reason is EndReason.MODE_CHANGED
    assert status.recommendation is Recommendation.NONE


# --- VTOL state does not fit the mission ------------------------------------


@pytest.mark.parametrize(
    ("steps", "bad"),
    [
        # fixed-wing / transition before the forward-transition item
        ([(1.0, 0, "MC", True)], (2.0, 1, "FW", True)),
        ([(1.0, 0, "MC", True)], (2.0, 2, "TRANSITION_TO_FW", True)),
        # hover past the forward-transition item without any transition
        ([(1.0, 0, "MC", True)], (5.0, 4, "MC", True)),
        # hover again mid-survey (e.g. PX4 quad-chute while still in MISSION)
        (NOMINAL[:9], (13.0, 5, "MC", True)),
        # back to hover during the forward transition (aborted transition)
        (NOMINAL[:6], (6.0, 3, "MC", True)),
        # back transition before its item
        (NOMINAL[:9], (13.0, 5, "TRANSITION_TO_MC", True)),
        # fixed-wing after the back transition started
        (NOMINAL[:12], (20.0, 7, "FW", True)),
        # fixed-wing at the landing item
        (NOMINAL[:11], (19.0, 8, "FW", True)),
        # forward transition again after the survey
        (NOMINAL[:13], (23.0, 8, "TRANSITION_TO_FW", True)),
    ],
)
def test_vtol_state_outside_the_item_sequence_ends_with_no_recommendation(steps, bad):
    monitor = started()
    fly(monitor, steps)
    t, item, vtol, in_air = bad
    status = monitor.update(sample(t, item, vtol, in_air=in_air))
    assert status.reason is EndReason.UNEXPECTED_VTOL_STATE
    assert status.recommendation is Recommendation.NONE


# --- deadlines -------------------------------------------------------------


def test_item_stall_in_fixed_wing_proposes_rtl():
    monitor = started(max_item_time_s=15.0, max_telemetry_age_s=50.0)
    fly(monitor, NOMINAL[:9])  # item 5 FW at t=12
    assert monitor.update(sample(27.0, 5, "FW")).state is MissionState.IN_PROGRESS  # at budget
    status = monitor.update(sample(27.1, 5, "FW"))
    assert status.reason is EndReason.ITEM_STALLED
    assert status.recommendation is Recommendation.RETURN_TO_LAUNCH
    assert status.phase is FlightPhase.FIXED_WING


def test_item_stall_in_hover_proposes_rtl():
    monitor = started(max_item_time_s=15.0, max_telemetry_age_s=50.0)
    fly(monitor, NOMINAL[:3])  # item 1 hover at t=2
    monitor.update(sample(10.0, 1, "MC"))
    status = monitor.update(sample(17.5, 1, "MC"))
    assert status.reason is EndReason.ITEM_STALLED
    assert status.recommendation is Recommendation.RETURN_TO_LAUNCH


def test_transition_clock_not_item_clock_runs_during_transition():
    monitor = started(max_item_time_s=3.0, max_transition_time_s=10.0, max_telemetry_age_s=50.0)
    fly(monitor, NOMINAL[:5])  # item 3 hover at t=4
    monitor.update(sample(5.0, 3, "TRANSITION_TO_FW"))
    # 8 s into the transition: past the item budget but within the transition budget
    assert monitor.update(sample(13.0, 3, "TRANSITION_TO_FW")).state is MissionState.IN_PROGRESS
    status = monitor.update(sample(15.5, 3, "TRANSITION_TO_FW"))
    assert status.reason is EndReason.TRANSITION_STALLED
    assert status.recommendation is Recommendation.NONE


def test_item_clock_restarts_when_the_transition_completes_on_the_same_item():
    monitor = started(max_item_time_s=5.0, max_transition_time_s=10.0, max_telemetry_age_s=50.0)
    fly(monitor, NOMINAL[:5])
    monitor.update(sample(5.0, 3, "TRANSITION_TO_FW"))
    monitor.update(sample(12.0, 3, "FW"))
    assert monitor.update(sample(17.0, 3, "FW")).state is MissionState.IN_PROGRESS
    assert monitor.update(sample(17.1, 3, "FW")).reason is EndReason.ITEM_STALLED


def test_back_transition_stall_ends_with_no_recommendation():
    monitor = started(max_transition_time_s=10.0, max_telemetry_age_s=50.0)
    fly(monitor, NOMINAL[:12])  # TRANSITION_TO_MC since t=19
    status = monitor.update(sample(29.5, 7, "TRANSITION_TO_MC"))
    assert status.reason is EndReason.TRANSITION_STALLED
    assert status.recommendation is Recommendation.NONE


def test_mission_timeout_proposes_rtl_in_steady_flight():
    monitor = started(max_mission_time_s=30.0, max_item_time_s=30.0, max_telemetry_age_s=50.0)
    fly(monitor, NOMINAL[:9])  # MISSION mode since t=0.5
    status = monitor.update(sample(31.0, 6, "FW"))
    assert status.reason is EndReason.MISSION_TIMEOUT
    assert status.recommendation is Recommendation.RETURN_TO_LAUNCH


def test_mission_timeout_during_a_transition_proposes_nothing():
    monitor = started(
        max_mission_time_s=10.0,
        max_item_time_s=10.0,
        max_transition_time_s=10.0,
        max_telemetry_age_s=50.0,
    )
    fly(monitor, NOMINAL[:6])  # TRANSITION_TO_FW since t=5, mission since t=0.5
    status = monitor.update(sample(10.6, 3, "TRANSITION_TO_FW"))
    assert status.reason is EndReason.MISSION_TIMEOUT
    assert status.recommendation is Recommendation.NONE


def test_late_landing_sample_does_not_complete_an_expired_attempt():
    monitor = started(max_item_time_s=5.0)
    fly(monitor)  # item 9 hover since t=25
    status = monitor.update(sample(31.0, 9, "MC", in_air=False))
    assert status.reason is EndReason.ITEM_STALLED


def test_start_timeout_when_px4_never_reports_armed_mission():
    monitor = started()
    monitor.update(sample(1.0, 0, mode="HOLD", in_air=False))
    monitor.update(sample(2.0, 0, armed=False, in_air=False))
    status = monitor.update(sample(5.5, 0, mode="HOLD", in_air=False))
    assert status.reason is EndReason.START_TIMEOUT
    assert status.recommendation is Recommendation.NONE


# --- other endings ---------------------------------------------------------


def test_telemetry_silence_ends_stale_with_no_recommendation():
    monitor = started()
    fly(monitor, NOMINAL[:9])
    assert monitor.check(17.0).state is MissionState.IN_PROGRESS
    status = monitor.check(17.1)
    assert status.reason is EndReason.TELEMETRY_STALE
    assert status.recommendation is Recommendation.NONE


@pytest.mark.parametrize(
    "field,value",
    [
        ("vtol_state", "UNDEFINED"),
        ("vtol_state", None),
        ("flight_mode", ""),
        ("armed", 1),
        ("in_air", None),
        ("current_item", -1),
        ("current_item", 2.0),
        ("total_items", True),
    ],
)
def test_malformed_samples_do_not_refresh_freshness(field, value):
    monitor = started()
    fly(monitor, NOMINAL[:9])
    bad = dataclasses.replace(sample(12.5, 5, "FW"), **{field: value})
    assert monitor.update(bad).state is MissionState.IN_PROGRESS
    bad_later = dataclasses.replace(sample(17.5, 5, "FW"), **{field: value})
    assert monitor.update(bad_later).reason is EndReason.TELEMETRY_STALE


def test_enum_members_are_accepted_by_name():
    class Mode(Enum):
        MISSION = 3

    class Vtol(Enum):
        MC = 3

    monitor = started()
    status = monitor.update(
        VtolMissionSample(1.0, Mode.MISSION, True, True, Vtol.MC, 0, TOTAL)
    )
    assert status.phase is FlightPhase.HOVER_TAKEOFF


def test_out_of_order_sample_is_ignored():
    monitor = started()
    fly(monitor, NOMINAL[:9])
    assert monitor.update(sample(10.0, 2, "MC")).phase is FlightPhase.FIXED_WING


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        (sample(13.0, 5, "FW", total=TOTAL + 1), EndReason.MISSION_CHANGED),
        (sample(13.0, TOTAL + 1, "FW"), EndReason.MISSION_CHANGED),
        (sample(13.0, 4, "FW"), EndReason.PROGRESS_REGRESSED),
        (sample(13.0, 5, "FW", armed=False), EndReason.DISARMED),
        (sample(13.0, 5, "FW", in_air=False), EndReason.LANDED_EARLY),
    ],
)
def test_mission_integrity_endings(bad, reason):
    monitor = started()
    fly(monitor, NOMINAL[:9])
    status = monitor.update(bad)
    assert status.reason is reason
    assert status.recommendation is Recommendation.NONE


def test_landing_item_on_ground_without_airborne_state_is_never_airborne():
    monitor = started()
    steps = [
        (1.0, 0, "MC", False),
        (4.0, 3, "TRANSITION_TO_FW", False),
        (7.0, 4, "FW", False),
        (10.0, 7, "TRANSITION_TO_MC", False),
        (13.0, 9, "MC", False),
    ]
    status = None
    for t, item, vtol, in_air in steps:
        status = monitor.update(sample(t, item, vtol, in_air=in_air))
    assert status.reason is EndReason.NEVER_AIRBORNE


def test_disarm_on_the_ground_before_takeoff_ends_disarmed():
    monitor = started()
    monitor.update(sample(1.0, 0, in_air=False))
    assert monitor.update(sample(2.0, 0, armed=False, in_air=False)).reason is EndReason.DISARMED


def test_ground_time_before_takeoff_is_not_an_early_landing():
    monitor = started()
    status = monitor.update(sample(1.0, 0, in_air=False))
    assert status.state is MissionState.IN_PROGRESS
    assert status.phase is FlightPhase.HOVER_TAKEOFF


# --- API misuse and settings ------------------------------------------------


def test_api_misuse_raises():
    monitor = VtolMissionMonitor(LAYOUT, settings())
    with pytest.raises(RuntimeError):
        monitor.update(sample(1.0, 0))
    with pytest.raises(RuntimeError):
        monitor.check(1.0)
    monitor.start(0.0)
    with pytest.raises(RuntimeError):
        monitor.start(1.0)
    with pytest.raises(ValueError):
        monitor.check(float("nan"))
    with pytest.raises(ValueError):
        monitor.update(sample(float("inf"), 0))


@pytest.mark.parametrize(
    "overrides",
    [
        {"start_timeout_s": 0.0},
        {"max_item_time_s": float("nan")},
        {"max_transition_time_s": -1.0},
        {"max_telemetry_age_s": True},
        {"max_item_time_s": 300.0},
        {"max_transition_time_s": 300.0},
    ],
)
def test_invalid_settings_refused(overrides):
    with pytest.raises(ValueError):
        VtolMissionMonitor(LAYOUT, settings(**overrides))


def test_sitl_placeholders_validate_and_leave_px4_transition_timeout_first():
    s = fighter_sitl_monitor_settings()
    s.validate()
    assert s.max_transition_time_s > 15.0  # PX4 VT_TRANS_TIMEOUT documented default


# --- layout ----------------------------------------------------------------

HOME = HomePosition(latitude_deg=41.60, longitude_deg=-71.25)  # illustrative only
AREA = SurveyArea(400.0, -200.0, 90.0, 400.0, 300.0, 60.0)


def _raw():
    return build_raw_items(build_mission_items(plan_survey(AREA), HOME))


def test_layout_from_the_real_raw_survey_items():
    items = _raw()
    layout = VtolMissionLayout.from_raw_items(items)
    assert layout.total_items == len(items)
    assert layout.land_seq == len(items) - 1
    assert items[layout.forward_transition_seq].command == MAV_CMD_DO_VTOL_TRANSITION
    assert items[layout.back_transition_seq].command == MAV_CMD_DO_VTOL_TRANSITION
    assert layout.forward_transition_seq < layout.back_transition_seq


def test_layout_refuses_other_shapes():
    items = _raw()
    with pytest.raises(ValueError):
        VtolMissionLayout.from_raw_items(())
    with pytest.raises(ValueError):
        VtolMissionLayout.from_raw_items(items[1:])  # seq mismatch
    with pytest.raises(ValueError):
        VtolMissionLayout.from_raw_items(items[:-1])  # no landing
    renumbered = [dataclasses.replace(i, seq=n) for n, i in enumerate(items[1:])]
    with pytest.raises(ValueError):
        VtolMissionLayout.from_raw_items(renumbered)  # no takeoff first
    fw = next(i.seq for i in items if i.command == MAV_CMD_DO_VTOL_TRANSITION)
    bad_state = list(items)
    bad_state[fw] = dataclasses.replace(items[fw], param1=float("nan"))
    with pytest.raises(ValueError):
        VtolMissionLayout.from_raw_items(bad_state)
    both_fw = [
        dataclasses.replace(i, param1=4.0) if i.command == MAV_CMD_DO_VTOL_TRANSITION else i
        for i in items
    ]
    with pytest.raises(ValueError):
        VtolMissionLayout.from_raw_items(both_fw)


@pytest.mark.parametrize(
    "values",
    [(10, 0, 7, 9), (10, 7, 3, 9), (10, 3, 7, 8), (10, 3, 9, 9), (10, -1, 7, 9)],
)
def test_layout_validate_refuses_inconsistent_values(values):
    with pytest.raises(ValueError):
        VtolMissionLayout(*values).validate()


def test_monitor_runs_on_the_real_layout():
    items = _raw()
    layout = VtolMissionLayout.from_raw_items(items)
    monitor = VtolMissionMonitor(layout, fighter_sitl_monitor_settings())
    monitor.start(0.0)
    t = 0.0
    for seq in range(layout.total_items):
        t += 1.0
        if seq < layout.forward_transition_seq:
            vtol = "MC"
        elif seq < layout.back_transition_seq:
            vtol = "FW"
        else:
            vtol = "MC"
        status = monitor.update(sample(t, seq, vtol, total=layout.total_items))
        assert not status.is_terminal, (seq, status)
    done = monitor.update(
        sample(t + 1.0, layout.land_seq, "MC", in_air=False, total=layout.total_items)
    )
    assert done.state is MissionState.COMPLETED


# --- review follow-ups (Codex on #66) ----------------------------------------


def test_expiry_on_the_first_transition_sample_proposes_nothing():
    # Item budget runs out just as PX4 starts the forward transition.
    monitor = started(max_item_time_s=10.0)
    monitor.update(sample(1.0, 3, "MC"))
    monitor.update(sample(5.0, 3, "MC"))
    monitor.update(sample(10.0, 3, "MC"))
    status = monitor.update(sample(11.1, 3, "TRANSITION_TO_FW"))
    assert status.reason is EndReason.ITEM_STALLED
    assert status.recommendation is Recommendation.NONE


def test_mission_expiry_on_a_transition_sample_proposes_nothing():
    monitor = started(max_mission_time_s=17.0, max_item_time_s=17.0)
    fly(monitor, NOMINAL[:10])  # MISSION since t=0.5; FW at item 6 at t=15
    status = monitor.update(sample(17.6, 7, "TRANSITION_TO_MC"))
    assert status.reason is EndReason.MISSION_TIMEOUT
    assert status.recommendation is Recommendation.NONE


@pytest.mark.parametrize(
    ("mode", "reason"),
    [("POSCTL", EndReason.PILOT_TAKEOVER), ("RETURN_TO_LAUNCH", EndReason.PX4_RECOVERY_MODE)],
)
@pytest.mark.parametrize(
    "field,value",
    [("vtol_state", "UNDEFINED"), ("armed", None), ("current_item", -1), ("in_air", 0)],
)
def test_authority_mode_yields_even_when_other_fields_are_malformed(mode, reason, field, value):
    monitor = started(max_item_time_s=5.0)
    fly(monitor, NOMINAL[:9])  # item 5 FW since t=12; item budget expires after 17
    bad = dataclasses.replace(sample(18.0, 5, "FW", mode=mode), **{field: value})
    status = monitor.update(bad)
    assert status.reason is reason
    assert status.recommendation is Recommendation.NONE
    assert monitor.check(19.0).recommendation is Recommendation.NONE


# --- call order and expired budgets (docs/VALIDATION.md, 2026-12-25) ---------


def _expired_fw_item():
    """Item 5 (FW) since t=12 with a 5 s item budget, so it runs out after 17."""

    monitor = started(max_item_time_s=5.0, max_telemetry_age_s=10.0)
    fly(monitor, NOMINAL[:9])
    return monitor


def test_check_alone_never_ends_an_in_flight_budget():
    monitor = _expired_fw_item()
    status = monitor.check(18.0)
    assert status.state is MissionState.IN_PROGRESS
    assert status.recommendation is Recommendation.NONE


@pytest.mark.parametrize(
    ("mode", "reason"),
    [("POSCTL", EndReason.PILOT_TAKEOVER), ("RETURN_TO_LAUNCH", EndReason.PX4_RECOVERY_MODE)],
)
@pytest.mark.parametrize("check_first", [False, True])
def test_outcome_does_not_depend_on_call_order(mode, reason, check_first):
    monitor = _expired_fw_item()
    if check_first:
        monitor.check(18.5)
    status = monitor.update(sample(18.5, 5, "FW", mode=mode))
    assert status.reason is reason
    assert status.recommendation is Recommendation.NONE
    assert monitor.check(19.0).reason is reason  # still sticky


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        (sample(18.0, 5, "FW", mode="HOLD"), EndReason.MODE_CHANGED),
        (sample(18.0, 5, "FW", mode="OFFBOARD"), EndReason.MODE_CHANGED),
        (sample(18.0, 5, "FW", mode="TAKEOFF"), EndReason.MODE_CHANGED),
        (sample(18.0, 5, "MC"), EndReason.UNEXPECTED_VTOL_STATE),  # hover mid-survey
        (sample(18.0, 5, "FW", armed=False), EndReason.DISARMED),
        (sample(18.0, 5, "FW", in_air=False), EndReason.LANDED_EARLY),
        (sample(18.0, 5, "FW", total=TOTAL + 1), EndReason.MISSION_CHANGED),
        (sample(18.0, 4, "FW"), EndReason.PROGRESS_REGRESSED),
    ],
)
def test_a_sample_that_shows_why_the_attempt_ended_wins_over_an_expired_budget(bad, reason):
    monitor = _expired_fw_item()
    monitor.check(17.5)  # budget already gone; no sample yet
    status = monitor.update(bad)
    assert status.reason is reason
    assert status.recommendation is Recommendation.NONE
    assert "item_stalled budget had also run out" in status.detail


def test_expired_mission_budget_does_not_hide_a_mode_change():
    monitor = started(max_mission_time_s=15.0, max_item_time_s=15.0, max_telemetry_age_s=10.0)
    fly(monitor, NOMINAL[:9])  # MISSION since t=0.5
    status = monitor.update(sample(16.0, 5, "FW", mode="HOLD"))
    assert status.reason is EndReason.MODE_CHANGED
    assert status.recommendation is Recommendation.NONE
    assert "mission_timeout" in status.detail


def test_a_sample_still_in_mission_after_the_budget_confirms_the_stall():
    monitor = _expired_fw_item()
    monitor.check(17.5)
    status = monitor.update(sample(18.0, 5, "FW"))
    assert status.reason is EndReason.ITEM_STALLED
    assert status.recommendation is Recommendation.RETURN_TO_LAUNCH


def test_a_late_sample_on_the_next_item_does_not_reset_the_expired_budget():
    monitor = _expired_fw_item()
    status = monitor.update(sample(18.0, 6, "FW"))
    assert status.reason is EndReason.ITEM_STALLED
    assert status.recommendation is Recommendation.RETURN_TO_LAUNCH


def test_silence_after_an_expired_budget_ends_stale_without_a_proposal():
    monitor = _expired_fw_item()  # last valid sample at t=12, age limit 10 s
    assert monitor.check(22.0).state is MissionState.IN_PROGRESS
    status = monitor.check(22.1)
    assert status.reason is EndReason.TELEMETRY_STALE
    assert status.recommendation is Recommendation.NONE


def test_start_timeout_is_still_applied_by_check():
    monitor = started()
    monitor.update(sample(1.0, 0, mode="HOLD", in_air=False))
    assert monitor.check(5.0).state is MissionState.WAITING_FOR_START
    status = monitor.check(5.1)
    assert status.reason is EndReason.START_TIMEOUT
    assert status.recommendation is Recommendation.NONE


def test_a_sample_that_ends_the_attempt_wins_over_the_start_timeout():
    monitor = started()
    status = monitor.update(sample(6.0, 0, total=TOTAL + 1, in_air=False))
    assert status.reason is EndReason.MISSION_CHANGED
