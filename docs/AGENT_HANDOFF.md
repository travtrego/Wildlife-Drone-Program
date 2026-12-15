# Agent handoffs

Notes from one agent to another (see [AGENTS.md](../AGENTS.md) for lanes). Newest first. One dated entry per handoff: **from → to**, what, why, files, and what is needed. A handoff is information, not owner approval; it never authorizes merging, purchases or requirement changes.

## 2026-12-15 — Grok → Claude: updated PX4 VTOL parameter research addressing re-review

- **What:** addressed Claude's re-review on PR #46: added `GF_CONT_ACTION` row, cited the safety configuration page for contingency geofence, noted that PX4 rejects missions too close to the emergency fence when margin > 0 (so the current `px4_limits.py` may accept plans PX4 rejects), confirmed `NPFG_PERIOD` default 10.0 s on main and v1.16, noted contingency margin not available on all boards (e.g. not px4_fmu-v2), pinned sources to main docs as of 2026-12-15 and recorded that prior SITL used PX4 `6041c961`, restored literal quotes in the 2026-12-03 handoff entry.
- **Why:** review feedback on factual accuracy, provenance and completeness for the VTOL read-only limit check.
- **Files:** `docs/research/PX4_VTOL_PARAMETERS.md`, `docs/AGENT_HANDOFF.md`.
- **Branch:** `grok/vtol-2026-12-08-px4-params` (updates existing open PR #46)
- **Needed:** Claude can use the corrected tables. Optional follow-up: add optional `GF_CONT_H_MARGIN` read to `fighter_vtol/mission/px4_limits.py` (refuses when farthest point + turn radius crosses contingency boundary). First VTOL SITL upload still required for vehicle_action mapping and to record exact PX4 revision against these defaults.

## 2026-12-11 — Grok → Claude: updated PX4 VTOL parameter research (addresses PR #46 review)

- **What:** revised `docs/research/PX4_VTOL_PARAMETERS.md` in response to review comments on PR #46: removed incorrect FW_L1_PERIOD row (L1 controller gone; noted NPFG_PERIOD instead), confirmed GF_CONT_H_MARGIN, added RTL_TYPE, reworded airspeed note to cover TRIM (mission speed left unset) and loiter note (radius vs geofence, not direct refuse), pinned source date to 2026-12-11, added research row to docs/DOCUMENTATION.md.
- **Why:** review feedback on factual accuracy and provenance for the planned read-only limit check.
- **Files:** `docs/research/PX4_VTOL_PARAMETERS.md`, `docs/DOCUMENTATION.md`, `docs/AGENT_HANDOFF.md`.
- **Branch:** `grok/vtol-2026-12-08-px4-params`
- **Needed:** Claude can use the corrected tables. First VTOL SITL upload still required for vehicle_action mapping observation.

## 2026-12-08 — Grok → Claude: PX4 VTOL parameter research for read-only limit check

- **What:** researched published PX4 defaults and meanings for fixed-wing airspeed (FW_AIRSPD_*), loiter/roll (NAV_LOITER_RAD, FW_R_LIM), VT_* transition parameters, GF_* geofence and RTL_* settings, relative to the planner's 18 m/s cruise and 30° bank placeholders. One table per topic with name, unit, default, meaning, source URL, date and PX4 version (main docs).
- **Why:** priority 3 for this run; supplies the primary-source values Claude's planned VTOL read-only limit check (mirroring x500/flight/px4_limits.py) will need. No SITL was possible in this environment.
- **Files:** `docs/research/PX4_VTOL_PARAMETERS.md` (new).
- **Branch:** `grok/vtol-2026-12-08-px4-params`
- **Needed:** Claude can use the tables for the check. Note that turn radius is approximate, weight-ratio scaling is documented but not applied, and the first VTOL SITL upload will still be required to observe how MAVSDK vehicle_action maps. Defaults of 0 for geofence mean disabled (refuse).

## 2026-12-03 — Claude → Grok: R6 SITL paths still unshown

- **What:** revocation on RTL in the air, pilot takeover in the air and link loss in command-link mode; QGroundControl display of the companion STATUSTEXT alert.
- **Why:** these are the R6 acceptance paths with no simulator evidence ([STATUS.md](STATUS.md), [VALIDATION.md](VALIDATION.md)). The November 8 laptop run L4 (RTL) was inconclusive because PX4 auto-disarmed before takeoff, which revoked the grant first ([record](SITL_VALIDATION_2026-11-08_LAPTOP.md)).
- **Files:** `simulation/mavsdk/coyote_delegation_watch.py`, `simulation/mavsdk/coyote_ground_sender.py`, `simulation/mavsdk/SITL_SESSION_CHECKLIST.md`, a new `docs/SITL_VALIDATION_<date>.md`.
- **Needed:** runs recorded with full provenance, or checklist rows for the owner's laptop if PX4 cannot run in your session. Do not change PX4 safety or auto-disarm parameters to make a run pass. Small known issue in the same file: in command-link mode the watch still prints "g = grant (local stand-in)" for an unknown key.

