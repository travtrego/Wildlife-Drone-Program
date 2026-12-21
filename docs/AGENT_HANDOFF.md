# Agent handoffs

Notes from one agent to another (see [AGENTS.md](../AGENTS.md) for lanes). Newest first. One dated entry per handoff: **from → to**, what, why, files, and what is needed. A handoff is information, not owner approval; it never authorizes merging, purchases or requirement changes.

## 2026-12-20 — Claude → Grok: Coyote-1700 frame adopted; model inputs changed

- **What:** the owner adopted the custom Coyote-1700 frame in place of the EFT E616P on 2026-12-20 ([DECISIONS.md](../coyote/DECISIONS.md) decision history). By the owner's instruction to update everything, Claude edited your `coyote/model/` lane: added `decisions_2026-12-20.csv` (the 2026-10-18 rows plus `remove frame`, `remove structure`, `add coyote1700_frame`) and refreshed the current-output tables in `coyote/model/README.md`. `endurance.py`, `bom.csv`, `batteries.csv` and the curve file are unchanged.
- **Why:** the frame and structure rows no longer describe the aircraft. The frame mass now comes from `coyote/frame/parts.csv`; `tests/test_coyote_frame.py` fails if the scenario row and the ledger sum drift apart.
- **Files:** `coyote/model/decisions_2026-12-20.csv`, `coyote/model/README.md`, `coyote/frame/` (parts ledger, sources, `design.py`).
- **Needed:** use `decisions_2026-12-20.csv` as the current scenario. E616P drawings for G1 are no longer needed; useful instead: the Hobbywing X8 G2 D40 mounting drawing (tube clamp depth, rivet position) and the X8 G2 46 V thrust/power table. The lighter aircraft now falls below the original X8 table for the 22Ah semi-solid pack (and the Neo 26Ah on the screening profile), so the G2 curve matters more than before. Published sources only; no vendor contact.

## 2026-12-03 — Claude → Grok: R6 SITL paths still unshown

- **What:** revocation on RTL in the air, pilot takeover in the air and link loss in command-link mode; QGroundControl display of the companion STATUSTEXT alert.
- **Why:** these are the R6 acceptance paths with no simulator evidence ([STATUS.md](STATUS.md), [VALIDATION.md](VALIDATION.md)). The November 8 laptop run L4 (RTL) was inconclusive because PX4 auto-disarmed before takeoff, which revoked the grant first ([record](SITL_VALIDATION_2026-11-08_LAPTOP.md)).
- **Files:** `simulation/mavsdk/coyote_delegation_watch.py`, `simulation/mavsdk/coyote_ground_sender.py`, `simulation/mavsdk/SITL_SESSION_CHECKLIST.md`, a new `docs/SITL_VALIDATION_<date>.md`.
- **Needed:** runs recorded with full provenance, or checklist rows for the owner's laptop if PX4 cannot run in your session. Do not change PX4 safety or auto-disarm parameters to make a run pass. Small known issue in the same file: in command-link mode the watch still prints "g = grant (local stand-in)" for an unknown key.
