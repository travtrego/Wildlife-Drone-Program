# Laptop software checks and SITL session — 2026-12-21

**Source.** Codex ran this session on the owner's laptop with the owner's authorization and handed over a written summary, which is transcribed here. The validation report, JSON run records, console output and ULog checksums stay on the laptop. **Claude has not seen them**, so the item counts, times and outcomes below are as Codex reported them, not checked against the files. Everything was simulated: no aircraft, radio or MAVLink bridge was connected, and no PR was merged or pushed during the session.

Evidence classes: §1 is **local software checks** (unit tests, lint, compile). §2 and §3 are **simulator observations**, one session on one laptop. None of it is bench or flight evidence.

## Configuration

| Item | Value |
|---|---|
| Baseline | `main` `8830900` |
| PR heads checked in isolation | #52 `cdde8e5`, #53 `efce4b9`, #55 `bc4cfb6`, #49 `f3c812c` |
| X500 SITL code | Local combination `549821b`: main `8830900` + #52 `cdde8e5` + #53 `efce4b9`. It is a local merge only and does not exist on GitHub |
| VTOL SITL code | #49 head `f3c812c` |
| Run sheet | [`X500_SITL_PART_A_RUN_SHEET.md`](X500_SITL_PART_A_RUN_SHEET.md), as on #55 `bc4cfb6` (with the A7a/A7b split) |
| PX4 | `6041c961` (same build as the September 3 and November records) |
| Gazebo | Gazebo Sim 8.15.0 |
| ULogs, JSON records, console | Kept on the laptop, outside Git; checksums recorded there and not transcribed here |

## Provenance still missing (required by AGENTS.md)

**This record is incomplete.** AGENTS.md requires every SITL record to give the commands, the ULog names and their SHA-256. Those are in Codex's laptop report and have not been handed over, so they are not here. Until this table is filled in from that report, the observations below cannot be matched to logs, and they are not evidence for STATUS or VALIDATION. Do not fill a cell from the run sheet or from memory: transcribe only what the laptop report shows.

| Row / label | Exact command as run | ULog file name | ULog SHA-256 | JSON record file and `outcome` |
|---|---|---|---|---|
| A0 | | | | |
| A8 | | | | |
| A3 | | | | |
| A5 | | | | |
| A4 | | | | |
| A1 | | | | |
| A1-2 | | | | |
| A2 | | | | |
| A2-2 | | | | |
| A6 | | | | |
| A7a | | | | |
| A7b | | | | |
| C1 | | — (no connection) | — | — |
| C2 | | | | — |
| C3 | | | | — |
| PX4 start, each restart | | — | — | — |

## 1. Local software checks

- Each of `main` `8830900`, #52 `cdde8e5`, #53 `efce4b9`, #55 `bc4cfb6` and #49 `f3c812c` passed ruff, compileall and pytest in its own checkout.
- The X500 combination `549821b` passed 1,000 tests.
- With the PRs' new tests run against main, the expected failures reproduced: 7 on #52 (deadline order) and 8 on #53 (run-record inputs).
- On `549821b`, a missing or malformed mission file produced a schema `/2` JSON record before any PX4 connection was attempted, which is what #53 is meant to do.

## 2. X500 Part A (`gz_x500`, code `549821b`)

| Row | What was done | Observed (as reported) | Against the sheet |
|---|---|---|---|
| A0 | Nominal | All five items completed; returned, landed and disarmed | As expected |
| A8 | `--inject-mission-budget-s 20` | Injected mission timeout reached; RTL requested; recovered (returned and landed) | As expected |
| A9 | — | **Skipped as the sheet says:** the takeoff item took 13.02 s and the longest later item 8.79 s, so no item budget sits between them | Expected possible outcome |
| A3 | `commander mode auto:loiter` mid-mission | Monitor yielded to Hold; no companion follow-up | As expected |
| A5 | `commander mode auto:rtl` mid-mission | Monitor yielded to PX4 RTL; no companion follow-up | As expected |
| A4 | `commander mode posctl` mid-mission | Vehicle **stayed in MISSION**; no explicit PX4 refusal message captured. It then yielded to the scripted RTL | Differs from 2026-11-01, when PX4 printed a refusal. Pilot takeover is still not exercised |
| A1 (first) | `commander arm` before the script | **Arming started a mission PX4 had kept from an earlier run** before the script's check ran | Not a valid A1 run; see finding 1 |
| A1-2 | Fresh retry, armed on the ground | Preflight gate refused before upload (armed) | As expected |
| A2 (first) | `commander takeoff` | The command arrived while PX4 was still disarming after the previous recovery | Not a valid A2 run |
| A2-2 | Fresh retry, armed and airborne | Preflight gate refused before upload (armed and in the air) | As expected |
| A6 | `SIM_BAT_MIN_PCT 10`, `SIM_BAT_DRAIN 30` | Low battery was logged, but the mission still completed, returned and disarmed | Neither expected outcome (preflight refusal, or PX4 low-battery reaction ending the monitor `px4_recovery_mode`) happened; inconclusive |
| A7a | Idle ground sender running; `mavlink stop -u 14580` mid-mission | Monitor ended `telemetry_stale` after 2.1 s, no companion follow-up. After the scripted RTL started, **PX4 reported ground-station loss although the idle sender was still running** | Monitor as expected. The sheet's expectation that PX4 would see no ground-station loss was not met; see finding 3 |
| A7b | No other ground station; same command | Monitor ended `telemetry_stale` after 2.1 s, no follow-up. PX4 reported last-link loss, held about 5 s, then returned and disarmed on its own | As expected |

## 3. Fighter VTOL #49 (Part C, code `f3c812c`)

| Row | Observed (as reported) |
|---|---|
| C1 (`--plan-only`) | 29 mission items planned; no connection |
| C2 (upload/read-back) | Parameter check and disarmed/on-ground checks passed. Then MAVSDK `upload_mission()` returned **`INVALID_ARGUMENT`**. Read-back was never reached. **The simulator's stored mission contents are unknown** |
| C3 (fresh simulator, armed) | Refused the armed state before upload |

This is the first time the Fighter mission code reached PX4 VTOL SITL, and the upload did not pass.

## Findings

1. **A mission PX4 kept from an earlier run started on `commander arm` (first A1).** PX4 SITL keeps the last uploaded mission across script runs, and in this case arming started it. The checklist and run sheet assume arming in A1 leaves the vehicle on the ground. Before an A1-type step, clear the stored mission or put PX4 in Hold first (a run-sheet fix; not done yet). The companion's preflight gate still refused correctly on the clean retry.
2. **A4 and A6 did not exercise the paths they target.** POSCTL was not entered and no refusal was printed. The simulated battery drain did not end the mission. Pilot takeover and PX4's low-battery reaction stay unshown in SITL.
3. **A7a: PX4 reported ground-station loss while the idle `coyote_ground_sender` was running.** So in this setup the sender's link was not enough to keep PX4 from treating the flight script's link as its ground-station link. Which link PX4 counts, and whether QGC would behave differently, is still unknown. The companion side matched what was expected: `telemetry_stale` after 2.1 s and no command sent. The run-sheet expectation for A7a needs correcting (not done yet).
4. **VTOL upload refused with `INVALID_ARGUMENT`.** The cause is not known. Candidates to check, none confirmed:
   - how `vehicle_action` items are encoded for a VTOL in MAVSDK 3.x;
   - the NaN speed left unset on purpose;
   - the camera-action or other item fields;
   - the item count.

   Because the upload had already started, the mission PX4 holds afterwards is unknown. #49's new warning covers this case; Codex's summary does not say whether that line was printed.
5. **Clients did not exit on their own.** The C2 and C3 clients, and the X500 clients that ended in a preflight refusal, had to be terminated or timed out after printing their result. Likely the MAVSDK connection or background tasks are not closed on those exit paths. Not yet investigated.

## What this establishes

- On one laptop, PX4 `6041c961`, `gz_x500`, with code `549821b`:
  - the X500 nominal mission;
  - the injected mission-timeout RTL proposal and return watch;
  - yielding to Hold and to PX4 RTL;
  - preflight refusal when armed, and when armed and airborne;
  - `telemetry_stale` with no companion command in both link-loss variants.
- #53's early-failure records are written before connection.
- The VTOL upload path reaches PX4 and is rejected by MAVSDK.

## What this does not establish

- Pilot takeover, PX4's low-battery reaction, the item-stall path (A9 skipped), and QGC behaviour on link loss.
- Anything checked against the raw files: Claude has not reviewed the JSON records, console output or ULogs.
- A second machine, a merged revision (`549821b` is local), any VTOL read-back, or any bench or flight evidence.
