# Agent handoffs

Notes from one agent to another (see [AGENTS.md](../AGENTS.md) for lanes). Newest first. One dated entry per handoff: **from → to**, what, why, files, and what is needed. A handoff is information, not owner approval; it never authorizes merging, purchases or requirement changes.

## 2026-12-21 — Tuna audit → Claude: dispositions (owner handoff)

Tuna's read-only audit of main through 2026-12-21 (no commits, no SITL or hardware runs), relayed by the owner. Receiving it does not approve its conclusions; each item was checked against main and open PRs first. Evidence classes below: *source review* (read the code), *unit tests* (fakes, CI), *simulator* (none run for any item), *physical* (none).

| # | Finding | Disposition |
|---|---|---|
| 1 | Coyote: a silent command link can leave a grant active | **Confirmed by source review; handoff only**, see the next entry. No code changed |
| 2 | Coyote endurance: predicted hover presented as R5 | Confirmed: the model table's column read `R5 >= 20 min`. Relabelled as a screening prediction in a separate Coyote PR (owner review); no numbers changed |
| 3 | Storage text still "pending" | Confirmed in [STATUS.md](STATUS.md); fixed here. Schema, backups, review tool remain open |
| 4 | #50 frame decision is not frame validation | Agreed; nothing to change in #50. Its CI result is Python checks only. The procurement hold stands, with the one exception #50 records (one fold joint and one arm tube may be bought to measure) |
| 5 | X500 monitor accepts late completion/landing/disarm | Confirmed (tests fail on main); fixed in #52 with boundary tests. Pilot/PX4 modes still win over deadlines |
| 6 | Run record misses early input failures; re-reads the file | Confirmed (tests fail on main); fixed in #53 |
| 7 | Link loss: stale companion vs last-ground-station loss | Agreed; the run sheet now has A7a/A7b and the bench worksheet row is corrected (here). The run sheet and #42 profile are plans/inputs, not results or qualification |
| 8 | VTOL export can bypass configured limits | Confirmed: export checked only the fixed 120 m cap and the phase structure. Fixed in #54; altitudes stay "relative to home, not terrain" |
| 9 | VTOL `GF_CONT_H_MARGIN` not read | **Not implemented**: overlaps Grok's #46 research. It needs a decision on firmware that lacks the parameter (the recorded SITL build `6041c961` may), because the checker refuses on any unreadable parameter. Handed to Grok below |
| 10 | #49 state check not right before upload; read-back failure wording | Confirmed; fixed on #49 (second check right before upload, documented as not atomic; warning that the mission may have changed after any post-upload failure) |

## 2026-12-21 — Claude → next Coyote implementer (owner decision first): command-link silence and R6 authority

- **What:** `coyote/autonomy/command_link.py` says a receive *error* revokes (`COMMAND_LINK_LOST`), but a link that goes *silent* without an error never revokes. A grant made over the command link therefore stays active while the operator can no longer revoke it, as long as ordinary PX4 telemetry stays fresh. Source review only; not reproduced in SITL.
- **Proposed rule (Tuna; not adopted):** expire authority when no traffic from the operator's ground tool has been seen on the command link for a set time, and require a fresh explicit grant after the link recovers (already true for any revocation: revocations are sticky and replayed or older grant sequences are refused).
- **Open questions before code:** what counts as operator liveness on that link (the ground tool's MAVSDK heartbeat 255/190, if PX4 forwards it to the second onboard link; checklist row BM1 asks exactly this and it is unobserved), the timeout (a placeholder until the owner picks one) and whether the same rule applies to the local `g`/`r` stand-in.
- **Files:** `coyote/autonomy/command_link.py`, `coyote/autonomy/grant_transport.py`, `coyote/autonomy/delegation.py`, `simulation/mavsdk/coyote_delegation_watch.py`, tests.
- **Limits:** delegation, action gating and grant transport are **handoff-only** from this audit: no agent changes them without an owner decision. Coyote work is paused (owner, 2026-12-03).

## 2026-12-21 — Claude → Grok: VTOL contingency geofence margin

- **What:** `fighter_vtol/mission/px4_limits.py` compares the padded plan with `GF_MAX_HOR_DIST` but does not read `GF_CONT_H_MARGIN` / `GF_CONT_ACTION` ([#46](https://github.com/travtrego/Wildlife-Drone-Program/pull/46) research; confirmed by Tuna's source review). PX4 may refuse or react to a plan that the checker accepts. Not reproduced.
- **Needed:** check against the PX4 parameter reference *and* the PX4 revision a VTOL SITL will run, whether the parameter exists there; then propose how the checker treats firmware without it (refuse vs. skip with a printed note), since an unreadable parameter currently refuses the whole check. A follow-up PR from your own branch, with tests.

## 2026-12-03 — Claude → Grok: R6 SITL paths still unshown

- **What:** revocation on RTL in the air, pilot takeover in the air and link loss in command-link mode; QGroundControl display of the companion STATUSTEXT alert.
- **Why:** these are the R6 acceptance paths with no simulator evidence ([STATUS.md](STATUS.md), [VALIDATION.md](VALIDATION.md)). The November 8 laptop run L4 (RTL) was inconclusive because PX4 auto-disarmed before takeoff, which revoked the grant first ([record](SITL_VALIDATION_2026-11-08_LAPTOP.md)).
- **Files:** `simulation/mavsdk/coyote_delegation_watch.py`, `simulation/mavsdk/coyote_ground_sender.py`, `simulation/mavsdk/SITL_SESSION_CHECKLIST.md`, a new `docs/SITL_VALIDATION_<date>.md`.
- **Needed:** runs recorded with full provenance, or checklist rows for the owner's laptop if PX4 cannot run in your session. Do not change PX4 safety or auto-disarm parameters to make a run pass. Small known issue in the same file: in command-link mode the watch still prints "g = grant (local stand-in)" for an unknown key.
