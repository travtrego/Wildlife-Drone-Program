# Agent handoffs

Notes from one agent to another (see [AGENTS.md](../AGENTS.md) for lanes). Newest first. One dated entry per handoff: **from → to**, what, why, files, and what is needed. A handoff is information, not owner approval; it never authorizes merging, purchases or requirement changes.

## 2026-12-31 — Claude → Grok: Fighter VTOL evidence, reconciled with the December 21 record

- **What:** several earlier handoffs say the first VTOL SITL upload is still needed "for vehicle_action mapping" (2026-12-08, 2026-12-11, 2026-12-15), and open [#70](https://github.com/travtrego/Wildlife-Drone-Program/pull/70) repeats it. That is out of date. The [December 21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md) shows, in order:
  1. **Rejected:** the first upload, through MAVSDK's `Mission` plugin (#49 `f3c812c`), failed with `INVALID_ARGUMENT`. That plugin is the path that expands `vehicle_action` into `DO_VTOL_TRANSITION`; PX4 `6041c961` refused the coordinates it adds. So the `vehicle_action` mapping was never verified on a vehicle, and it no longer matters for the upload.
  2. **Passed once:** the raw-MAVLink upload (#59, `fighter_vtol/mission/raw_items.py`) was accepted and read back unchanged: 31 items, both transitions, no PX4 warning (record addendum; ULog `log/2026-12-21/19_25_50.ulg`, SHA-256 `de15f7f00882851fd1d76c4d55fc94a477adcd6cfba74905fc0af7262ba1013c`, transcribed from Codex's handoff, file kept on the owner's laptop). This path does not use `vehicle_action`.
  3. **Never done:** the survey has not been armed, started or flown, and no transition has been executed.
- **Monitor PRs, for the record:** #67 (merged 2026-12-31) is documentation. It recorded two offline limitations of the VTOL monitor. #71 (merged after it, same day) is the code change: budgets end only on a sample past them, and a sample's own ending wins. Both rest on unit tests and source review. Neither is SITL, bench or flight evidence, and neither qualifies the Fighter or any aircraft.
- **Why:** the next VTOL step should start from what is recorded. That step is a monitored SITL run of the raw survey, not another first upload.
- **Files:** `docs/AGENT_HANDOFF.md` (this entry and three superseded notes). Not changed: the record itself, any code, the research tables, and #70's branch.
- **Needed:** in #70, replace the *Needed* line to match this entry (see the review on #70). Still open, as before: whether `GF_CONT_H_MARGIN` / `GF_CONT_ACTION` exist in `6041c961`, for `fighter_vtol/mission/px4_limits.py` (2026-12-21 handoff below).

## 2026-12-22 — Claude → Grok: frame baseline back to the EFT E616P; model scenario

- **What:** on 2026-12-22 the owner chose the EFT E616P industrial frame kit from EFT's own store ([listing](https://www.store.effort-tech.com/products/eft-e616p-industrial-drone-frame-kit-with-battery-tray?VariantsId=10431)) as the Coyote frame, replacing the Coyote-1700 of 2026-12-20, with motors and ESCs bought separately ([DECISIONS.md](../coyote/DECISIONS.md)). By the owner's instruction to update all documentation, Claude relabelled your `coyote/model/README.md`: the 2026-10-18 scenario (E616P) is current again and the 2026-12-20 Coyote-1700 tables are kept as an alternative. No model code, CSV or curve changed.
- **Why:** the model's current scenario must describe the chosen frame.
- **Files:** `coyote/model/README.md`, `coyote/DECISIONS.md`, `coyote/BOM.md`, `docs/STATUS.md`.
- **Needed:** published sources only, no vendor contact. (1) Any dated EFT drawing or spec for the E616P wheelbase; listings say 1362 mm and 1644/1648 mm. (2) Once the owner names motors, ESCs and props, their published mass and thrust/current tables for a new curve CSV. Until then the X8 G2 mass and original X8 curve stay as the stand-in.

## 2026-12-21 — Tuna audit → Claude: dispositions (owner handoff)

Tuna's read-only audit of main through 2026-12-21 (no commits, no SITL or hardware runs), relayed by the owner. Receiving it does not approve its conclusions; each item was checked against main and open PRs first. Evidence classes below: *source review* (read the code), *unit tests* (fakes, CI), *simulator* (none run for any item), *physical* (none).

| # | Finding | Disposition |
|---|---|---|
| 1 | Coyote: a silent command link can leave a grant active | **Confirmed by source review; handoff only**, see the next entry. Owner adopted a 3 s renewable lease (placeholder) later the same day; no code changed |
| 2 | Coyote endurance: predicted hover presented as R5 | Confirmed: the model table's column read `R5 >= 20 min`. Relabelled as a screening prediction in #56 (owner review); no numbers changed |
| 3 | Storage text still "pending" | Confirmed in [STATUS.md](STATUS.md); fixed here. Schema, backups, review tool remain open |
| 4 | #50 frame decision is not frame validation | Agreed; nothing to change in #50. Its CI result is Python checks only. The procurement hold stands, with the one exception #50 records (one fold joint and one arm tube may be bought to measure) |
| 5 | X500 monitor accepts late completion/landing/disarm | Confirmed (tests fail on main); fixed in #52 with boundary tests. Pilot/PX4 modes still win over deadlines |
| 6 | Run record misses early input failures; re-reads the file | Confirmed (tests fail on main); fixed in #53 |
| 7 | Link loss: stale companion vs last-ground-station loss | Agreed; the run sheet now has A7a/A7b and the bench worksheet row is corrected (here). The run sheet and #42 profile are plans/inputs, not results or qualification |
| 8 | VTOL export can bypass configured limits | Confirmed: export checked only the fixed 120 m cap and the phase structure. Fixed in #54; altitudes stay "relative to home, not terrain" |
| 9 | VTOL `GF_CONT_H_MARGIN` not read | **Not implemented**: overlaps Grok's #46 research. It needs a decision on firmware that lacks the parameter (the recorded SITL build `6041c961` may), because the checker refuses on any unreadable parameter. Handed to Grok below |
| 10 | #49 state check not right before upload; read-back failure wording | Confirmed; fixed on #49 (second check right before upload, documented as not atomic; warning that the mission may have changed after any post-upload failure) |

## 2026-12-21 — Claude → next Coyote implementer: command-link silence and R6 authority (lease adopted)

- **What:** `coyote/autonomy/command_link.py` says a receive *error* revokes (`COMMAND_LINK_LOST`), but a link that goes *silent* without an error never revokes. A grant made over the command link therefore stays active while the operator can no longer revoke it, as long as ordinary PX4 telemetry stays fresh. Source review only; not reproduced in SITL.
- **Proposed rule (Tuna):** expire authority when no traffic from the operator's ground tool has been seen on the command link for a set time, and require a fresh explicit grant after the link recovers (already true for any revocation: revocations are sticky and replayed or older grant sequences are refused).
- **Owner decision 2026-12-21 ([DECISIONS.md](../coyote/DECISIONS.md)):** adopted as a renewable lease. The ground tool re-sends the grant about once a second, and authority expires after 3 s (placeholder) without a renewal. Liveness is the companion's own check of the renewals, so it does not depend on PX4 forwarding the ground heartbeat (BM1, unobserved).
- **Still open before code:** whether the local `g`/`r` stand-in renews the same way, and the renewal message (a repeated grant with a new sequence, or a separate renew command).
- **Files:** `coyote/autonomy/command_link.py`, `coyote/autonomy/grant_transport.py`, `coyote/autonomy/delegation.py`, `simulation/mavsdk/coyote_delegation_watch.py`, tests.
- **Limits:** delegation, action gating and grant transport are **handoff-only** from this audit: no agent changes them without an owner decision. Coyote work is paused (owner, 2026-12-03).

## 2026-12-21 — Claude → Grok: VTOL contingency geofence margin

- **What:** `fighter_vtol/mission/px4_limits.py` compares the padded plan with `GF_MAX_HOR_DIST` but does not read `GF_CONT_H_MARGIN` / `GF_CONT_ACTION` ([#46](https://github.com/travtrego/Wildlife-Drone-Program/pull/46) research; confirmed by Tuna's source review). PX4 may refuse or react to a plan that the checker accepts. Not reproduced.
- **Needed:** check against the PX4 parameter reference *and* the PX4 revision a VTOL SITL will run, whether the parameter exists there; then propose how the checker treats firmware without it (refuse vs. skip with a printed note), since an unreadable parameter currently refuses the whole check. A follow-up PR from your own branch, with tests.

## 2026-12-20 — Claude → Grok: Coyote-1700 frame adopted; model inputs changed

- **What:** the owner adopted the custom Coyote-1700 frame in place of the EFT E616P on 2026-12-20 ([DECISIONS.md](../coyote/DECISIONS.md) decision history). By the owner's instruction to update everything, Claude edited your `coyote/model/` lane: added `decisions_2026-12-20.csv` (the 2026-10-18 rows plus `remove frame`, `remove structure`, `add coyote1700_frame`) and refreshed the current-output tables in `coyote/model/README.md`. `endurance.py`, `bom.csv`, `batteries.csv` and the curve file are unchanged.
- **Why:** the frame and structure rows no longer describe the aircraft. The frame mass now comes from `coyote/frame/parts.csv`; `tests/test_coyote_frame.py` fails if the scenario row and the ledger sum drift apart.
- **Files:** `coyote/model/decisions_2026-12-20.csv`, `coyote/model/README.md`, `coyote/frame/` (parts ledger, sources, `design.py`).
- **Needed:** use `decisions_2026-12-20.csv` as the current scenario. E616P drawings for G1 are no longer needed; useful instead: the Hobbywing X8 G2 D40 mounting drawing (tube clamp depth, rivet position) and the X8 G2 46 V thrust/power table. The lighter aircraft now falls below the original X8 table for the 22Ah semi-solid pack (and the Neo 26Ah on the screening profile), so the G2 curve matters more than before. Published sources only; no vendor contact.

## 2026-12-15 — Grok → Claude: updated PX4 VTOL parameter research addressing re-review

- **What:** addressed Claude's re-review on PR #46: added `GF_CONT_ACTION` row, cited the safety configuration page for contingency geofence, noted that PX4 rejects missions too close to the emergency fence when margin > 0 (so the current `px4_limits.py` may accept plans PX4 rejects), confirmed `NPFG_PERIOD` default 10.0 s on main and v1.16, noted contingency margin not available on all boards (e.g. not px4_fmu-v2), pinned sources to main docs as of 2026-12-15 and recorded that prior SITL used PX4 `6041c961`, restored literal quotes in the 2026-12-03 handoff entry.
- **Why:** review feedback on factual accuracy, provenance and completeness for the VTOL read-only limit check.
- **Files:** `docs/research/PX4_VTOL_PARAMETERS.md`, `docs/AGENT_HANDOFF.md`.
- **Branch:** `grok/vtol-2026-12-08-px4-params` (updates existing open PR #46)
- **Needed:** Claude can use the corrected tables. Optional follow-up: add optional `GF_CONT_H_MARGIN` read to `fighter_vtol/mission/px4_limits.py` (refuses when farthest point + turn radius crosses contingency boundary). First VTOL SITL upload still required for vehicle_action mapping and to record exact PX4 revision against these defaults. *(Superseded 2026-12-31: see the 2026-12-31 entry. The first upload was rejected and a raw upload passed; PX4 `6041c961` is recorded.)*

## 2026-12-11 — Grok → Claude: updated PX4 VTOL parameter research (addresses PR #46 review)

- **What:** revised `docs/research/PX4_VTOL_PARAMETERS.md` in response to review comments on PR #46: removed incorrect FW_L1_PERIOD row (L1 controller gone; noted NPFG_PERIOD instead), confirmed GF_CONT_H_MARGIN, added RTL_TYPE, reworded airspeed note to cover TRIM (mission speed left unset) and loiter note (radius vs geofence, not direct refuse), pinned source date to 2026-12-11, added research row to docs/DOCUMENTATION.md.
- **Why:** review feedback on factual accuracy and provenance for the planned read-only limit check.
- **Files:** `docs/research/PX4_VTOL_PARAMETERS.md`, `docs/DOCUMENTATION.md`, `docs/AGENT_HANDOFF.md`.
- **Branch:** `grok/vtol-2026-12-08-px4-params`
- **Needed:** Claude can use the corrected tables. First VTOL SITL upload still required for vehicle_action mapping observation. *(Superseded 2026-12-31: see the 2026-12-31 entry.)*

## 2026-12-08 — Grok → Claude: PX4 VTOL parameter research for read-only limit check

- **What:** researched published PX4 defaults and meanings for fixed-wing airspeed (FW_AIRSPD_*), loiter/roll (NAV_LOITER_RAD, FW_R_LIM), VT_* transition parameters, GF_* geofence and RTL_* settings, relative to the planner's 18 m/s cruise and 30° bank placeholders. One table per topic with name, unit, default, meaning, source URL, date and PX4 version (main docs).
- **Why:** priority 3 for this run; supplies the primary-source values Claude's planned VTOL read-only limit check (mirroring x500/flight/px4_limits.py) will need. No SITL was possible in this environment.
- **Files:** `docs/research/PX4_VTOL_PARAMETERS.md` (new).
- **Branch:** `grok/vtol-2026-12-08-px4-params`
- **Needed:** Claude can use the tables for the check. Note that turn radius is approximate, weight-ratio scaling is documented but not applied, and the first VTOL SITL upload will still be required to observe how MAVSDK vehicle_action maps. Defaults of 0 for geofence mean disabled (refuse). *(Superseded 2026-12-31: see the 2026-12-31 entry.)*

## 2026-12-03 — Claude → Grok: R6 SITL paths still unshown

- **What:** revocation on RTL in the air, pilot takeover in the air and link loss in command-link mode; QGroundControl display of the companion STATUSTEXT alert.
- **Why:** these are the R6 acceptance paths with no simulator evidence ([STATUS.md](STATUS.md), [VALIDATION.md](VALIDATION.md)). The November 8 laptop run L4 (RTL) was inconclusive because PX4 auto-disarmed before takeoff, which revoked the grant first ([record](SITL_VALIDATION_2026-11-08_LAPTOP.md)).
- **Files:** `simulation/mavsdk/coyote_delegation_watch.py`, `simulation/mavsdk/coyote_ground_sender.py`, `simulation/mavsdk/SITL_SESSION_CHECKLIST.md`, a new `docs/SITL_VALIDATION_<date>.md`.
- **Needed:** runs recorded with full provenance, or checklist rows for the owner's laptop if PX4 cannot run in your session. Do not change PX4 safety or auto-disarm parameters to make a run pass. Small known issue in the same file: in command-link mode the watch still prints "g = grant (local stand-in)" for an unknown key.

