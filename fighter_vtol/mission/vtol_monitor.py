"""Deterministic monitor for a running Fighter VTOL survey mission.

Once the raw survey mission (``fighter_vtol/mission/raw_items.py``) has been
uploaded, verified and started by PX4, the companion/ground script must decide
from telemetry alone which phase the flight is in (hover takeoff, forward
transition, fixed-wing survey, back transition, hover landing), whether it is
still progressing, has completed, or has ended for another reason. This module
makes that decision deterministically so it can be unit-tested without MAVSDK,
a simulator or an aircraft.

Authority boundary
------------------
* The monitor **never commands the vehicle**. It imports no MAVSDK and opens no
  connection; it only classifies samples the caller passes in.
* PX4 keeps stabilization, transitions (including its own transition timeout
  ``VT_TRANS_TIMEOUT`` and quad-chute), fixed-wing guidance, geofence,
  failsafes, RTL and pilot override. A pilot mode or PX4's RTL/LAND ends the
  attempt with **no** recommendation: the companion yields. These rules win
  over every deadline.
* Only when the mission stops advancing in a steady hover or fixed-wing state
  (an item exceeds its time budget, or the whole mission exceeds its budget)
  while PX4 is still in MISSION mode does the monitor end with a *proposed*
  ``RETURN_TO_LAUNCH``. Whether to send it is the caller's decision; PX4
  decides how to fly it. No RTL is proposed while PX4 reports a transition:
  a transition that runs past the companion budget ends ``TRANSITION_STALLED``
  with no recommendation, because PX4's transition timeout owns that case.
* Telemetry that stops arriving ends the attempt with no recommendation.
* Time budgets end an attempt only on a telemetry sample taken after the
  budget ran out (:meth:`VtolMissionMonitor.update`), never on
  :meth:`VtolMissionMonitor.check` alone, so a pilot or PX4 mode reported by
  that sample is not lost to a timer. If that sample itself shows why the
  attempt ended (a mode change, a VTOL state that does not fit, a disarm, an
  early landing, a changed mission), that ending is reported, with no
  recommendation, instead of the budget. A late sample can never complete or
  advance an attempt whose budget has run out.
* Any VTOL state that does not fit the uploaded item sequence (fixed-wing
  before the forward-transition item, hover again before the back-transition
  item, fixed-wing after it) ends ``UNEXPECTED_VTOL_STATE`` with no
  recommendation: the companion no longer knows what PX4 is doing and stops
  proposing anything.

Every timing value comes from :class:`VtolMonitorSettings`, which the caller
fills with **model inputs**; :func:`fighter_sitl_monitor_settings` gives SITL
development placeholders only.

Telemetry conventions (MAVSDK-Python 3.x; **not yet observed** for a VTOL in
PX4 SITL): ``telemetry.flight_mode()`` names, ``telemetry.armed()``,
``telemetry.in_air()``, ``telemetry.vtol_state()`` names (``MC``, ``FW``,
``TRANSITION_TO_FW``, ``TRANSITION_TO_MC``; ``UNDEFINED`` is treated as
malformed) and ``mission_raw.mission_progress()`` where ``current`` is the
sequence number of the active raw item. Whether PX4 keeps the
``DO_VTOL_TRANSITION`` item current for the whole transition, and whether
``current`` reaches ``total`` after the landing, are unobserved; the rules
below accept either.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from fighter_vtol.mission.raw_items import (
    MAV_CMD_DO_VTOL_TRANSITION,
    MAV_CMD_NAV_LAND,
    MAV_CMD_NAV_TAKEOFF,
    MAV_VTOL_STATE_FW,
    MAV_VTOL_STATE_MC,
    RawItem,
)

# PX4 flight-mode names as reported by MAVSDK ``telemetry.flight_mode()``.
PILOT_CONTROLLED_MODES = frozenset(
    {"MANUAL", "STABILIZED", "ALTCTL", "POSCTL", "ACRO", "RATTITUDE"}
)
AUTOPILOT_RECOVERY_MODES = frozenset({"RETURN_TO_LAUNCH", "LAND"})
MISSION_MODE = "MISSION"
# Modes accepted once the vehicle is on the ground at the landing item. PX4 is
# expected to stay in MISSION; HOLD is tolerated in case it reports the end of
# the mission that way (unobserved for a VTOL).
LANDED_COMPLETION_MODES = frozenset({MISSION_MODE, "HOLD"})

# MAVSDK ``telemetry.VtolState`` member names.
VTOL_MC = "MC"
VTOL_FW = "FW"
VTOL_TO_FW = "TRANSITION_TO_FW"
VTOL_TO_MC = "TRANSITION_TO_MC"
_VTOL_STATES = frozenset({VTOL_MC, VTOL_FW, VTOL_TO_FW, VTOL_TO_MC})
_TRANSITION_STATES = frozenset({VTOL_TO_FW, VTOL_TO_MC})


class MissionState(Enum):
    WAITING_FOR_START = "waiting_for_start"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ENDED = "ended"


class FlightPhase(Enum):
    NOT_STARTED = "not_started"
    HOVER_TAKEOFF = "hover_takeoff"
    FORWARD_TRANSITION = "forward_transition"
    FIXED_WING = "fixed_wing"
    BACK_TRANSITION = "back_transition"
    HOVER_LANDING = "hover_landing"
    LANDED = "landed"


# Order in which the phases must appear; never goes backwards.
_PHASE_ORDER = {
    FlightPhase.NOT_STARTED: 0,
    FlightPhase.HOVER_TAKEOFF: 1,
    FlightPhase.FORWARD_TRANSITION: 2,
    FlightPhase.FIXED_WING: 3,
    FlightPhase.BACK_TRANSITION: 4,
    FlightPhase.HOVER_LANDING: 5,
    FlightPhase.LANDED: 6,
}


class EndReason(Enum):
    START_TIMEOUT = "start_timeout"
    PILOT_TAKEOVER = "pilot_takeover"
    PX4_RECOVERY_MODE = "px4_recovery_mode"
    MODE_CHANGED = "mode_changed"
    DISARMED = "disarmed"
    LANDED_EARLY = "landed_early"
    NEVER_AIRBORNE = "never_airborne"
    MISSION_CHANGED = "mission_changed"
    PROGRESS_REGRESSED = "progress_regressed"
    UNEXPECTED_VTOL_STATE = "unexpected_vtol_state"
    TRANSITION_STALLED = "transition_stalled"
    ITEM_STALLED = "item_stalled"
    MISSION_TIMEOUT = "mission_timeout"
    TELEMETRY_STALE = "telemetry_stale"


class Recommendation(Enum):
    NONE = "none"
    RETURN_TO_LAUNCH = "return_to_launch"


_RTL_RECOMMENDED = frozenset({EndReason.ITEM_STALLED, EndReason.MISSION_TIMEOUT})


def _is_finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_index(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


@dataclass(frozen=True)
class VtolMissionLayout:
    """Where the phase-changing items sit in the uploaded raw mission.

    ``forward_transition_seq`` / ``back_transition_seq`` are the sequence
    numbers of the ``DO_VTOL_TRANSITION`` items (FW / MC); ``land_seq`` is the
    ``NAV_LAND`` item, which must be last.
    """

    total_items: int
    forward_transition_seq: int
    back_transition_seq: int
    land_seq: int

    def validate(self) -> None:
        values = (
            self.total_items,
            self.forward_transition_seq,
            self.back_transition_seq,
            self.land_seq,
        )
        if not all(_is_index(v) for v in values):
            raise ValueError("layout values must be non-negative integers")
        if not (
            0 < self.forward_transition_seq < self.back_transition_seq < self.land_seq
        ):
            raise ValueError(
                "require 0 < forward_transition_seq < back_transition_seq < land_seq"
            )
        if self.land_seq != self.total_items - 1:
            raise ValueError("the landing item must be the last item")

    @classmethod
    def from_raw_items(cls, items: Sequence[RawItem]) -> VtolMissionLayout:
        """Locate the transitions and landing in ``items``; refuse any other shape.

        Requires ``NAV_TAKEOFF`` first, exactly one forward and one back
        ``DO_VTOL_TRANSITION`` in that order, and ``NAV_LAND`` last and only
        once, with ``seq`` equal to the list position.
        """

        if not items:
            raise ValueError("no raw items")
        for position, item in enumerate(items):
            if item.seq != position:
                raise ValueError(f"raw item at position {position} has seq {item.seq}")
        if items[0].command != MAV_CMD_NAV_TAKEOFF:
            raise ValueError("first raw item is not NAV_TAKEOFF")
        forward = [
            i.seq for i in items
            if i.command == MAV_CMD_DO_VTOL_TRANSITION and _state(i) == MAV_VTOL_STATE_FW
        ]
        back = [
            i.seq for i in items
            if i.command == MAV_CMD_DO_VTOL_TRANSITION and _state(i) == MAV_VTOL_STATE_MC
        ]
        other = [
            i.seq for i in items
            if i.command == MAV_CMD_DO_VTOL_TRANSITION
            and _state(i) not in (MAV_VTOL_STATE_FW, MAV_VTOL_STATE_MC)
        ]
        lands = [i.seq for i in items if i.command == MAV_CMD_NAV_LAND]
        if other:
            raise ValueError(f"transition items {other} have an unknown target state")
        if len(forward) != 1 or len(back) != 1:
            raise ValueError(
                f"expected one forward and one back transition; found {len(forward)} and "
                f"{len(back)}"
            )
        if len(lands) != 1:
            raise ValueError(f"expected one NAV_LAND; found {len(lands)}")
        layout = cls(
            total_items=len(items),
            forward_transition_seq=forward[0],
            back_transition_seq=back[0],
            land_seq=lands[0],
        )
        layout.validate()
        return layout


def _state(item: RawItem) -> int | None:
    p1 = item.param1
    if not _is_finite_number(p1):
        return None
    return int(round(p1))


@dataclass(frozen=True)
class VtolMonitorSettings:
    """Per-aircraft timing budget. Every field is a model input, not a measurement."""

    start_timeout_s: float
    max_item_time_s: float
    max_transition_time_s: float
    max_mission_time_s: float
    max_telemetry_age_s: float

    def validate(self) -> None:
        for name in (
            "start_timeout_s",
            "max_item_time_s",
            "max_transition_time_s",
            "max_mission_time_s",
            "max_telemetry_age_s",
        ):
            value = getattr(self, name)
            if not _is_finite_number(value) or value <= 0:
                raise ValueError(f"{name} must be a positive finite number")
        if self.max_item_time_s > self.max_mission_time_s:
            raise ValueError("max_item_time_s must not exceed max_mission_time_s")
        if self.max_transition_time_s > self.max_mission_time_s:
            raise ValueError("max_transition_time_s must not exceed max_mission_time_s")


def fighter_sitl_monitor_settings() -> VtolMonitorSettings:
    """SITL DEVELOPMENT PLACEHOLDERS for the Fighter survey; not measurements.

    None of these numbers is a Fighter measurement, a PX4 parameter or a
    validated envelope. They must be revised from a logged VTOL SITL survey,
    then from controlled flights (issue #2), before use beyond simulation.
    """

    settings = VtolMonitorSettings(
        start_timeout_s=15.0,  # placeholder: start ack -> armed MISSION mode reported
        # placeholder: one item incl. the hover climb or the longest survey line
        # the planner allows (about 3 km at the 18 m/s model cruise is ~170 s)
        max_item_time_s=240.0,
        # placeholder: kept above PX4's documented VT_TRANS_TIMEOUT default
        # (15 s; docs/research/PX4_VTOL_PARAMETERS.md, not read from the vehicle)
        # so PX4's own transition abort acts first
        max_transition_time_s=30.0,
        max_mission_time_s=1800.0,  # placeholder: whole survey; not an energy budget
        max_telemetry_age_s=2.0,  # placeholder: same as the X500 SITL monitor
    )
    settings.validate()
    return settings


@dataclass(frozen=True)
class VtolMissionSample:
    """One combined telemetry observation taken at ``time_s`` (monotonic seconds)."""

    time_s: float
    flight_mode: object
    armed: object
    in_air: object
    vtol_state: object
    current_item: object
    total_items: object


@dataclass(frozen=True)
class VtolMissionStatus:
    state: MissionState
    phase: FlightPhase = FlightPhase.NOT_STARTED
    reason: EndReason | None = None
    recommendation: Recommendation = Recommendation.NONE
    current_item: int | None = None
    total_items: int | None = None
    detail: str = ""

    @property
    def is_terminal(self) -> bool:
        return self.state in (MissionState.COMPLETED, MissionState.ENDED)


@dataclass(frozen=True)
class _Ending:
    """An ending decided but not yet applied to the monitor's status."""

    reason: EndReason
    detail: str
    current: int | None
    total: int | None
    propose: bool = True


def normalize_name(value: object) -> str:
    """Upper-case name of a MAVSDK enum member or a string; ``UNKNOWN`` otherwise."""

    name = getattr(value, "name", value)
    if isinstance(name, str) and name.strip():
        return name.strip().upper()
    return "UNKNOWN"


class VtolMissionMonitor:
    """Classify a running VTOL survey from telemetry samples.

    Call :meth:`start` right after the caller's start request is acknowledged,
    feed every sample to :meth:`update`, and call :meth:`check` periodically so
    silence is detected when no samples arrive. :meth:`check` applies only the
    telemetry-age rule and the start timeout; the in-flight budgets are applied
    by :meth:`update`, so the outcome does not depend on whether :meth:`check`
    or :meth:`update` runs first. Terminal results are sticky.
    """

    def __init__(self, layout: VtolMissionLayout, settings: VtolMonitorSettings) -> None:
        layout.validate()
        settings.validate()
        self._layout = layout
        self._settings = settings
        self._status = VtolMissionStatus(MissionState.WAITING_FOR_START, detail="not started")
        self._started_at: float | None = None
        self._mission_mode_at: float | None = None
        self._last_valid_at: float | None = None
        self._last_sample_at: float | None = None
        self._item: int | None = None
        self._vtol: str | None = None
        self._steady_since: float | None = None
        self._transition_since: float | None = None
        self._was_airborne = False

    @property
    def status(self) -> VtolMissionStatus:
        return self._status

    def start(self, now_s: float) -> VtolMissionStatus:
        if not _is_finite_number(now_s):
            raise ValueError("start time must be finite")
        if self._started_at is not None:
            raise RuntimeError("monitor already started; create a new one per attempt")
        self._started_at = now_s
        self._last_valid_at = now_s
        self._status = VtolMissionStatus(MissionState.WAITING_FOR_START, detail="start requested")
        return self._status

    def update(self, sample: VtolMissionSample) -> VtolMissionStatus:
        if self._started_at is None:
            raise RuntimeError("call start() before update()")
        if not _is_finite_number(sample.time_s):
            raise ValueError("sample time must be finite")
        if self._status.is_terminal:
            return self._status
        if self._last_sample_at is not None and sample.time_s < self._last_sample_at:
            return self._status  # out of order: ignored; staleness keeps running
        self._last_sample_at = sample.time_s
        mode = normalize_name(sample.flight_mode)

        # Pilot and PX4 recovery modes win over every other rule, including
        # validity of the other fields: a recognised authority-changing mode
        # with, say, an undefined VTOL state must still yield, never let a
        # later check() propose RTL from the previous state.
        if mode in PILOT_CONTROLLED_MODES or mode in AUTOPILOT_RECOVERY_MODES:
            current = sample.current_item if _is_index(sample.current_item) else None
            total = sample.total_items if _is_index(sample.total_items) else None
            if mode in PILOT_CONTROLLED_MODES:
                return self._end(EndReason.PILOT_TAKEOVER, f"pilot mode {mode}", current, total)
            return self._end(EndReason.PX4_RECOVERY_MODE, f"PX4 mode {mode}", current, total)

        if not self._sample_is_valid(sample):
            return self.check(sample.time_s)

        now = sample.time_s
        self._last_valid_at = now
        vtol = normalize_name(sample.vtol_state)
        current = sample.current_item
        total = sample.total_items

        # Budgets are measured on the state before this sample, so a late
        # sample cannot complete or reset the attempt it belongs to. If this
        # sample reports a transition, no RTL is proposed for the expiry.
        expired = self._expired_budget(now, incoming_vtol=vtol)

        if self._status.state is MissionState.WAITING_FOR_START:
            if mode != MISSION_MODE or not sample.armed:
                return self._commit(expired) if expired is not None else self.check(now)
            if expired is None:
                self._mission_mode_at = now

        outcome = self._classify(sample, mode, vtol)
        if isinstance(outcome, _Ending):
            # The sample itself shows why the attempt ended: report that, with
            # no recommendation, even if a budget ran out before it.
            if expired is not None:
                outcome = _Ending(
                    outcome.reason,
                    f"{outcome.detail} (the {expired.reason.value} budget had also run out)",
                    outcome.current,
                    outcome.total,
                )
            return self._commit(outcome)
        if expired is not None:
            return self._commit(expired)

        if sample.in_air:
            self._was_airborne = True
        if outcome is FlightPhase.LANDED:
            self._status = VtolMissionStatus(
                MissionState.COMPLETED,
                phase=FlightPhase.LANDED,
                current_item=current,
                total_items=total,
                detail=f"landed at item {current}/{total}",
            )
            return self._status

        phase = outcome
        # Item and steady-state clocks: a new item or a new VTOL state restarts
        # the item clock; a transition state runs the transition clock instead.
        if current != self._item or vtol != self._vtol:
            self._steady_since = None if vtol in _TRANSITION_STATES else now
        if vtol in _TRANSITION_STATES:
            if self._vtol != vtol:
                self._transition_since = now
        else:
            self._transition_since = None
        self._item = current
        self._vtol = vtol

        self._status = VtolMissionStatus(
            MissionState.IN_PROGRESS,
            phase=phase,
            current_item=current,
            total_items=total,
            detail=f"{phase.value}, item {current}/{total}",
        )
        return self._status

    def _classify(
        self, sample: VtolMissionSample, mode: str, vtol: str
    ) -> _Ending | FlightPhase:
        """What a valid sample shows, without changing any state.

        Returns an :class:`_Ending` (never with a recommendation) if the sample
        ends the attempt, :attr:`FlightPhase.LANDED` if it completes it, and
        otherwise the phase it places the flight in.
        """

        current = sample.current_item
        total = sample.total_items
        layout = self._layout
        if total != layout.total_items:
            return _Ending(
                EndReason.MISSION_CHANGED,
                f"PX4 reports {total} items, expected {layout.total_items}",
                current,
                total,
            )
        if current > total:
            return _Ending(
                EndReason.MISSION_CHANGED, f"item {current} beyond total {total}", current, total
            )
        if self._item is not None and current < self._item:
            return _Ending(
                EndReason.PROGRESS_REGRESSED,
                f"item went from {self._item} to {current}",
                current,
                total,
            )

        phase = self._phase_for(vtol, current)
        if phase is None:
            return _Ending(
                EndReason.UNEXPECTED_VTOL_STATE,
                f"VTOL state {vtol} at item {current} does not fit the mission "
                f"(transitions at {layout.forward_transition_seq} and "
                f"{layout.back_transition_seq})",
                current,
                total,
            )
        previous = self._status.phase
        if _PHASE_ORDER[phase] < _PHASE_ORDER[previous]:
            return _Ending(
                EndReason.UNEXPECTED_VTOL_STATE,
                f"phase went from {previous.value} to {phase.value}",
                current,
                total,
            )

        was_airborne = self._was_airborne or sample.in_air
        at_landing = current >= layout.land_seq and phase is FlightPhase.HOVER_LANDING
        on_ground = not sample.in_air

        if at_landing and on_ground:
            if not was_airborne:
                return _Ending(
                    EndReason.NEVER_AIRBORNE,
                    "landing item reported without observed airborne state",
                    current,
                    total,
                )
            if mode not in LANDED_COMPLETION_MODES:
                return _Ending(EndReason.MODE_CHANGED, f"mode {mode} at landing", current, total)
            # PX4 is expected to disarm on its own after landing; armed or not
            # is accepted here.
            return FlightPhase.LANDED

        if not sample.armed:
            return _Ending(EndReason.DISARMED, "vehicle disarmed", current, total)
        if mode != MISSION_MODE:
            return _Ending(EndReason.MODE_CHANGED, f"mode {mode} before completion", current, total)
        if was_airborne and on_ground:
            return _Ending(EndReason.LANDED_EARLY, "landed before completion", current, total)
        return phase

    def check(self, now_s: float) -> VtolMissionStatus:
        """Apply the telemetry-age rule and the start timeout at ``now_s``.

        In-flight time budgets are not applied here: they end an attempt only
        on a sample taken after the budget ran out (see :meth:`update`).
        """

        if self._started_at is None:
            raise RuntimeError("call start() before check()")
        if not _is_finite_number(now_s):
            raise ValueError("check time must be finite")
        if self._status.is_terminal:
            return self._status
        s = self._settings
        current, total = self._status.current_item, self._status.total_items
        if self._last_valid_at is not None and now_s - self._last_valid_at > s.max_telemetry_age_s:
            return self._end(
                EndReason.TELEMETRY_STALE,
                f"no valid telemetry for {now_s - self._last_valid_at:.1f} s",
                current,
                total,
            )
        # Only the start timeout here: the in-flight budgets wait for a sample
        # (update), and telemetry silence is caught by the age rule above.
        if self._status.state is MissionState.WAITING_FOR_START:
            expired = self._expired_budget(now_s)
            if expired is not None:
                return self._commit(expired)
        return self._status

    def _phase_for(self, vtol: str, current: int) -> FlightPhase | None:
        """The phase ``vtol`` at item ``current`` means, or None if it does not fit.

        Tolerates one item of telemetry lag at each transition: hover at the
        forward-transition item (not started yet), fixed-wing at the
        back-transition item (not started yet), and a back transition still
        reported once the landing item is current.
        """

        fw_seq = self._layout.forward_transition_seq
        mc_seq = self._layout.back_transition_seq
        seen_fw = _PHASE_ORDER[self._status.phase] >= _PHASE_ORDER[FlightPhase.FORWARD_TRANSITION]
        if vtol == VTOL_MC:
            if not seen_fw:
                return FlightPhase.HOVER_TAKEOFF if current <= fw_seq else None
            # Hover again after the forward transition: only a completed back
            # transition at (or after) its item fits; anything earlier (for
            # example a PX4 quad-chute while still in MISSION) is unexpected.
            return FlightPhase.HOVER_LANDING if current >= mc_seq else None
        if vtol == VTOL_TO_FW:
            return FlightPhase.FORWARD_TRANSITION if fw_seq <= current < mc_seq else None
        if vtol == VTOL_FW:
            return FlightPhase.FIXED_WING if fw_seq <= current <= mc_seq else None
        if vtol == VTOL_TO_MC:
            return FlightPhase.BACK_TRANSITION if mc_seq <= current <= mc_seq + 1 else None
        return None  # pragma: no cover - filtered by _sample_is_valid

    def _expired_budget(
        self, now_s: float, incoming_vtol: str | None = None
    ) -> _Ending | None:
        """The budget ending due at ``now_s`` on the stored state; not applied."""

        s = self._settings
        current, total = self._status.current_item, self._status.total_items
        if self._status.state is MissionState.WAITING_FOR_START:
            if now_s - self._started_at > s.start_timeout_s:
                return _Ending(
                    EndReason.START_TIMEOUT, "PX4 did not report armed MISSION mode", None, None
                )
            return None
        # A transition reported by the stored state or by the sample being
        # applied suppresses any RTL proposal: PX4 owns transitions.
        in_transition = (
            self._vtol in _TRANSITION_STATES or incoming_vtol in _TRANSITION_STATES
        )
        during = self._vtol if self._vtol in _TRANSITION_STATES else incoming_vtol
        if (
            self._transition_since is not None
            and now_s - self._transition_since > s.max_transition_time_s
        ):
            return _Ending(
                EndReason.TRANSITION_STALLED,
                f"{self._vtol} longer than {s.max_transition_time_s:g} s; "
                "PX4's transition timeout owns this",
                current,
                total,
            )
        if (
            self._mission_mode_at is not None
            and now_s - self._mission_mode_at > s.max_mission_time_s
        ):
            if in_transition:
                return _Ending(
                    EndReason.MISSION_TIMEOUT,
                    f"mission time budget exceeded during {during}; no RTL proposed",
                    current,
                    total,
                    propose=False,
                )
            return _Ending(
                EndReason.MISSION_TIMEOUT, "mission time budget exceeded", current, total
            )
        if self._steady_since is not None and now_s - self._steady_since > s.max_item_time_s:
            if in_transition:
                return _Ending(
                    EndReason.ITEM_STALLED,
                    f"item {self._item} exceeded its time budget as PX4 reported "
                    f"{during}; no RTL proposed",
                    current,
                    total,
                    propose=False,
                )
            return _Ending(
                EndReason.ITEM_STALLED,
                f"item {self._item} in {self._vtol} exceeded its time budget",
                current,
                total,
            )
        return None

    def _sample_is_valid(self, sample: VtolMissionSample) -> bool:
        return (
            isinstance(sample.armed, bool)
            and isinstance(sample.in_air, bool)
            and _is_index(sample.current_item)
            and _is_index(sample.total_items)
            and normalize_name(sample.flight_mode) != "UNKNOWN"
            and normalize_name(sample.vtol_state) in _VTOL_STATES
        )

    def _commit(self, ending: _Ending) -> VtolMissionStatus:
        return self._end(
            ending.reason, ending.detail, ending.current, ending.total, propose=ending.propose
        )

    def _end(
        self,
        reason: EndReason,
        detail: str,
        current: int | None,
        total: int | None,
        *,
        propose: bool = True,
    ) -> VtolMissionStatus:
        recommendation = (
            Recommendation.RETURN_TO_LAUNCH
            if propose and reason in _RTL_RECOMMENDED
            else Recommendation.NONE
        )
        self._status = VtolMissionStatus(
            MissionState.ENDED,
            phase=self._status.phase,
            reason=reason,
            recommendation=recommendation,
            current_item=current,
            total_items=total,
            detail=detail,
        )
        return self._status
