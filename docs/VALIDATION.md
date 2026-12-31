# Validation evidence

This index separates source availability, automated checks, simulator runtime and physical-aircraft evidence.

**Evidence classes used on this page** (reconciled 2026-12-31 against main `5beba29`):
- **Design decision:** an owner choice recorded in a decisions file or PR (frame, architecture, requirement). It says what is intended, not that it works.
- **Unit tests / CI:** code checked with hand-written inputs or fakes on GitHub's runner. No PX4, Gazebo, MAVSDK runtime or aircraft.
- **Source review:** reading the code, sometimes with scratch inputs. Findings are not runtime results.
- **Simulator observation:** a recorded PX4 SITL run, with the revision and the limits stated in its record.
- **Physical qualification:** bench, ground or flight records on a real aircraft. **None exists for any aircraft in this repository.**

A plan, a run sheet or a checklist that has not been run is none of these.

| Record | Revision / location | What it establishes | Limit |
|---|---|---|---|
| Merged scaffold | [PR #5](https://github.com/travtrego/Wildlife-Drone-Program/pull/5), merge `2054580` | Initial configuration guards, smoke mission, six unit tests and CI | Code availability is not runtime or flight evidence |
| Latest inspected main CI | [Run 52934187601](https://github.com/travtrego/Wildlife-Drone-Program/actions/runs/52934187601), `5beba29` (inspected 2026-12-31; previously run 50891942625 on `92ae3a0`, 2026-12-22) | Successful lint, compile and unit workflow | Workflow does not run PX4/Gazebo or MAVSDK runtime |
| Recorded SITL validation | [Immutable September 3 report](https://github.com/travtrego/Wildlife-Drone-Program/blob/2cb5102ae6bbae4c927ae33f87a21d0abc249a27/docs/SITL_VALIDATION_2026-09-03.md) | Three successful headless X500 runs; commands, versions, warnings and ULog checksums | Existing prerequisites/PX4 build on one laptop |
| Validated branch CI | [Run 33792886591](https://github.com/travtrego/Wildlife-Drone-Program/actions/runs/33792886591), `2cb5102` | Successful lint, compile and 13 tests | Separate from live SITL evidence; PR #6 merged October 18 as `56872a8` |
| X500 waypoint mission SITL | [November 1 record](SITL_VALIDATION_2026-11-01.md), `7ef6c3d` | Upload/read-back and monitored waypoint mission (preflight gate, start, completion, RTL, landing) passed once in headless `gz_x500` | One nominal run on the same laptop; PX4 revision and ULog checksum not recorded; failure paths not exercised in SITL |
| X500 failure paths + Coyote R6 watch SITL | [November 1 afternoon record](SITL_VALIDATION_2026-11-01_FAILURE_PATHS.md), `adcffd8` | Monitor ends correctly on Hold and RTL; PX4 reports `system_status` CRITICAL during a GPS-loss failsafe; observed stream rates. Found two bugs (HOLD before final progress; oldest-stream age revoking grants), fixed afterwards and unit-tested only | One session, one laptop; checksums not recorded; pilot takeover, airborne preflight refusal, live-grant revocation paths and QGC display not exercised |
| R6 grant forwarding, PX4 SIH hexacopter (cloud) | [November 8 record](SITL_VALIDATION_2026-11-08_SIH.md), PX4 `6041c961` | PX4 forwards a ground `COMMAND_LONG` (255/190 → 1/191) to the companion links; fixed a shared `mavsdk_server` port in the SITL sender; with a second plain-MAVLink link the grant/revoke/refuse loop and `COMMAND_ACK` reply worked | SIH, not Gazebo; MAVSDK's own subscription received nothing; on the ground, disarmed only |
| R6 grant loop on the laptop (Gazebo `gz_x500`) | [November 8 laptop record](SITL_VALIDATION_2026-11-08_LAPTOP.md), main `cd2d374` | Ground tool showed ACCEPTED in Hold and REFUSED in POSCTL; a grant held in a 3 m hover was revoked with the ground alert on LAND | One session; PX4/Gazebo versions and checksums not re-recorded; RTL-in-air run inconclusive; QGC display not checked |
| X500 Part A + first VTOL upload attempt (rejected), laptop (`gz_x500`, `gz_standard_vtol`) | [December 21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md) §2–§3; PX4 `6041c961`, Gazebo 8.15.0. **X500:** local combination `549821b` (main `8830900` + #52 + #53; not on GitHub). Merging the same three inputs gives exactly the tree of main `e7f7d49`, and the X500 code paths are unchanged on main through `92ae3a0` (checked 2026-12-22 by reconstruction; `549821b` itself was not compared). **VTOL:** #49 `f3c812c`, whose `Mission`-plugin upload has since been replaced. Transcribed from Codex's handoffs | **Confirmed (simulator):** X500 nominal mission; injected mission-timeout RTL proposal and return watch; yield to Hold and to PX4 RTL (A3, A5: both ran before the first A1, and every run uploads and read-back-verifies its own mission before arming, so a mission PX4 had kept could not be the one flown; the record shows no residual-state effect on them); preflight refusal when armed and when armed and airborne (retries A1-2, A2-2); `telemetry_stale` with no companion command in both link-loss variants. **VTOL:** MAVSDK rejected the first upload with `INVALID_ARGUMENT`; no read-back | **Not results:** A4 (pilot takeover; POSCTL never engaged) and A6 (PX4 battery reaction; its JSON `pass` is the mission verdict, not a battery result) are inconclusive; A9 was skipped (no outcome, not a pass); the first A1 started a mission PX4 had kept. Raw files stay on the laptop; names, outcomes and SHA-256 transcribed only |
| Fighter VTOL raw upload/read-back, laptop (`gz_standard_vtol`) | [December 21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md), addendum; #59 head `fa83ccc` (the upload code on main `798bb36`/`92ae3a0` differs from it only in `fighter_vtol/README.md`); PX4 `6041c961`, Gazebo 8.15.0; ULog `19_25_50.ulg` | Upload/read-back only: 31 raw MAVLink items, including both `DO_VTOL_TRANSITION` items, accepted by PX4 and read back unchanged; no PX4 mission or feasibility warning | One session. **The mission has never been armed, started or flown**; no transition executed; Fighter numbers are placeholders (issue #2) |
| Fighter VTOL mission monitor (offline) | [PR #66](https://github.com/travtrego/Wildlife-Drone-Program/pull/66), main `7147aae`; ordering fix [PR #71](https://github.com/travtrego/Wildlife-Drone-Program/pull/71) (2026-12-31); `fighter_vtol/mission/vtol_monitor.py` | 95 unit tests with hand-written samples. Classifies phases and yields to pilot modes and PX4 RTL/LAND. Since #71, budgets end an attempt only on a sample taken after they ran out, and a sample that shows another mode or VTOL state wins over an expired budget. 14 of the new tests fail on `7147aae`'s monitor | **Offline classifier only; not SITL, bench or flight evidence, and not used by any script.** The two 2026-12-25 limitations below are resolved for this monitor by unit tests only. `telemetry_stale` still says only that valid samples stopped |
| X500 / Fighter / Coyote physical qualification | No completed acceptance record in inspected repository | Nothing yet established here | Ownership, installation, fit, power, endurance and real flight require their own records. A frame or component choice recorded in [coyote/DECISIONS.md](../coyote/DECISIONS.md) (Coyote-1700 on 2026-12-20; return to the EFT E616P on 2026-12-22, recorded in [#61](https://github.com/travtrego/Wildlife-Drone-Program/pull/61), merged 2026-12-23 as `50c2493`) is a design or procurement decision, not qualification evidence |

## Recorded runtime environment

The September 3 report records Windows 11/WSL2, Ubuntu 24.04.4, Python 3.12.3, MAVSDK 3.17.2, Gazebo 8.15.0 and PX4 `6041c961dd619b08f9a726a4052b1fadf1f98e94`. The final mission observed airborne state and at least 2.7m for a requested 3m before a five-second timed loiter and landing. Raw logs remain outside Git; checksums and paths are in the report.

A clean checkout/new virtual environment reproduced the workflow using installed prerequisites. Issue #4's checked “fresh machine” wording must not be read as evidence of a second independently provisioned machine. That broader exit criterion remains unproven.

## Current implementation boundary

Since PR #6 merged, default-branch smoke code binds explicitly to loopback, waits for airborne/altitude telemetry before loitering and fails on ended telemetry streams. The Coyote action gate (PR #8) is unit-tested only.

**X500 flight layer** (`x500/flight/`, `simulation/mavsdk/waypoint_*.py`, `flight_record.py`). The upload/read-back check, monitored waypoint flight and preflight gate passed one nominal headless run on 2026-11-01 ([record](SITL_VALIDATION_2026-11-01.md)). On 2026-12-21, with local code equivalent to main `e7f7d49` (see the table), one laptop session added:
- the return/landing watch after the RTL request;
- the mission-budget fault injection (A8);
- the JSON run record;
- yield to Hold and to PX4 RTL;
- preflight refusal when armed and when armed and airborne;
- `telemetry_stale` with no companion command, with and without a second ground station.

The record is [December 21](SITL_VALIDATION_2026-12-21_LAPTOP.md). Its ULogs, JSON run records and console output **stay on the owner's laptop**: their names, outcomes and SHA-256 are transcribed from Codex's handoffs and the files have not been reviewed in-repo. The same holds for the Fighter addendum below. Still not shown in SITL: pilot takeover (A4 inconclusive), PX4's low-battery reaction (A6 inconclusive), the item-stall path (A9 skipped), and QGroundControl's behaviour on link loss. The real-aircraft profile (`x500/flight/aircraft_profile.py`, `x500_real_profile.py`) is unit-tested only, unused by any script, and its 15 real-X500 inputs are all empty. The X500 bench and first-flight page is a plan, not a record. The X500 mission monitor (`x500/flight/mission_monitor.py`) shares the two outcome limitations recorded under *Monitor outcome limitations* below; read its `item_stalled`, `mission_timeout` and `telemetry_stale` results the same way.

**Fighter VTOL** (`fighter_vtol/mission/`, `simulation/mavsdk/vtol_upload_check.py`). Three steps happened in order, and only the second one passed:
1. **Rejected:** the first PX4 VTOL SITL upload (#49 `f3c812c`, MAVSDK `Mission` plugin) failed with `INVALID_ARGUMENT`.
2. **Passed once:** after the raw-MAVLink upload (#59), one upload and read-back passed (31 items, both transitions, no PX4 warning; record addendum).
3. **Never done:** the survey has not been armed, started or flown, and no transition has been executed.

The planner, the mission-item export (with the #54 envelope re-check in the second attempt) and the read-only PX4-limit check ran as part of those attempts and accepted the SITL plan. Their refusal paths are unit-tested only. The VTOL mission monitor (#66, `fighter_vtol/mission/vtol_monitor.py`) is unit-tested only and has the outcome limitations below.

**Coyote companion.** The MAVSDK telemetry pumps and R6 delegation watch (`coyote/autonomy/vehicle_link.py`) ran in the November 1 afternoon and November 8 SITL sessions (stream rates observed); their other paths are unit-tested only. The HEARTBEAT `system_status` failsafe source (`coyote/autonomy/failsafe_source.py`) saw CRITICAL during one SITL GPS-loss failsafe. The R6 grant/revoke `COMMAND_LONG` decoding (`coyote/autonomy/grant_transport.py`) received the ground tool's commands only through the second plain-MAVLink link (`coyote/autonomy/command_link.py`): on the ground in PX4 SIH and on the laptop's Gazebo `gz_x500`, where one grant held in a 3 m hover was revoked on LAND (November 8 records). MAVSDK's own `mavlink_direct` subscription received none. Revocation on RTL in the air, pilot takeover in the air and link loss in this mode, QGroundControl display of the alert, and the renewable lease adopted on 2026-12-21 (not implemented) are not yet shown.

Even explicit loopback is a network restriction, not proof that a vehicle is simulated. Do not bridge real hardware into this endpoint.

## Monitor outcome limitations (source review, 2026-12-25)

These applied to the Fighter VTOL monitor at main `7147aae` (#66); see *Fighter VTOL monitor after #71* at the end of this section. They still apply to the X500 monitor. The X500 monitor (`x500/flight/mission_monitor.py`) has the same structure and showed the same two results on the same kind of scratch inputs. Neither limitation was seen in SITL; both come from reading the code and feeding it hand-written samples. They are not flight-test results.

1. **The outcome depends on call order.** A monitor result is final once it is reached. `check(now)` applies the time rules without a sample; `update(sample)` applies the sample and then the time rules. So the same telemetry can give different results depending on which call runs first:
   - an item budget expires at 12.0 s and a POSCTL sample is stamped 12.5 s. `update` first gives `pilot_takeover` with no recommendation. `check(12.5)` first gives `item_stalled` with a **proposed RTL**, and the POSCTL sample that follows is ignored;
   - the same happens with a PX4 `RETURN_TO_LAUNCH` sample that arrives after a `check()` has already ended the attempt;
   - a delayed sample stamped before a `check()` that already ended the attempt `telemetry_stale` is ignored, even if it showed a pilot mode.
2. **An expired budget hides a new mode or VTOL state.** Pilot modes and PX4 RTL/LAND are checked before the budgets, but every other change is checked after them. If a budget has already expired when a sample arrives showing HOLD, OFFBOARD, TAKEOFF, or hover in the middle of the survey, the attempt ends `item_stalled` or `mission_timeout` with a **proposed RTL**. A real mode change is reported as a stall. The same sample before the expiry ends `mode_changed` or `unexpected_vtol_state` with no recommendation.

**How to read monitor results until this is resolved:**
- `item_stalled`, `mission_timeout` and `telemetry_stale` are **inconclusive** about why the attempt ended. Check them against the PX4 log (flight mode and VTOL state at that time) before recording any of them as a stall, a timeout or a link loss.
- A proposed RTL in those cases is a proposal from the companion only. PX4 and the pilot keep authority either way.
- Only a result that comes with matching PX4 log evidence counts in a SITL record. No monitor result, alone or combined with these tests, qualifies an aircraft.

**Not changed by this note:** the monitor code, its tests, SITL workflows, PX4 parameters, flight controls and hardware. A code change (for example, re-checking the newest sample's mode before a budget ending is accepted, or one documented call order) would need its own PR and tests.

**Fighter VTOL monitor after #71 (2026-12-31; unit tests only):** `check()` applies only the telemetry-age rule and the start timeout. The item, transition and mission budgets end an attempt only in `update()`, on a sample taken after the budget ran out. If that sample shows a pilot mode, PX4 RTL/LAND, another mode, a VTOL state that does not fit, a disarm, an early landing or a changed mission, that ending is reported with no recommendation and the detail notes the expired budget. Only a sample still in MISSION in a fitting state confirms `item_stalled` or `mission_timeout` (with a proposed RTL outside transitions). A late sample still never completes or advances the attempt. Both call orders in limitation 1 now give the same result, and limitation 2 no longer occurs. What remains: `telemetry_stale` still ignores a delayed sample stamped before the check that ended the attempt, and it says only that valid samples stopped, not why. For a Fighter SITL record, `item_stalled` and `mission_timeout` no longer need to be treated as inconclusive for these two reasons. Every monitor result still needs the matching PX4 log (flight mode and VTOL state) before it counts. The X500 monitor is unchanged; its fix touches `x500/` and needs owner review.

## Future evidence records

Record requirement, exact code/hardware configuration, procedure, acceptance criteria, result, log identifier/checksum and unresolved limits. CI is not SITL; SITL is not bench qualification; bench qualification is not flight acceptance. Keep test results separate from future test plans.
