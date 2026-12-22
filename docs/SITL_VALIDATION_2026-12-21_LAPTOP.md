# Laptop software checks and SITL session — 2026-12-21

**Source.** Codex ran this session on the owner's laptop with the owner's authorization and handed over a written summary and a provenance list (commands, ULog names, SHA-256), both transcribed here. The validation report, JSON run records, console output and ULogs themselves stay on the laptop. **Claude has not seen those files**, so the item counts, times and outcomes below are as Codex reported them, not checked against the files. Everything was simulated: no aircraft, radio or MAVLink bridge was connected, and no PR was merged or pushed during the session.

Evidence classes: §1 is **local software checks** (unit tests, lint, compile). §2 and §3 are **simulator observations**, one session on one laptop. None of it is bench or flight evidence.

## Configuration

| Item | Value |
|---|---|
| Baseline | `main` `8830900` |
| PR heads checked in isolation | #52 `cdde8e5`, #53 `efce4b9`, #55 `bc4cfb6`, #49 `f3c812c` |
| X500 SITL code | Local combination `549821be116cf68ff644a359c6f66adb0fb04ad0`: main `8830900` + #52 `cdde8e5` + #53 `efce4b9`. It is a local merge only and does not exist on GitHub. Checked 2026-12-22 by reconstruction: merging the same three inputs gives exactly the tree of main `e7f7d49` (#52 and #53 squash-merged), and the X500 code paths are unchanged on main through `92ae3a0`. `549821b`'s own tree hash was not compared, so this is equivalence by inputs, not a byte check of the tested checkout |
| VTOL SITL code | #49 head `f3c812cd2b773691bea101ef2bec6dfa4d908a14` (MAVSDK `Mission`-plugin upload; replaced by #59's raw upload, see the addendum) |
| Run sheet | [`X500_SITL_PART_A_RUN_SHEET.md`](X500_SITL_PART_A_RUN_SHEET.md), as on #55 `bc4cfb6` (with the A7a/A7b split) |
| PX4 | `6041c961dd619b08f9a726a4052b1fadf1f98e94` (same build as the September 3 and November records), binary `~/src/PX4-Autopilot/build/px4_sitl_default/bin/px4` |
| Gazebo / MAVSDK | Gazebo Sim 8.15.0; MAVSDK 3.17.2 |
| Machine | Owner laptop, WSL2 Ubuntu 24.04 |
| ULogs, JSON records, console | Kept on the laptop, outside Git. ULog names and SHA-256, and JSON record names, outcomes and SHA-256, are below; console output was not handed over |

## Commands and logs

Transcribed from Codex's provenance handoff (second message, 2026-12-21). Paths are shell variables as Codex gave them. Command text is as handed over; nothing was filled in from the run sheet.

**Python checks** (each detached checkout; interpreter and ruff from the existing checkout's virtualenv, with imported code paths checked against the active worktree):

~~~bash
.venv/bin/ruff check shared simulation coyote fighter_vtol x500 tests
.venv/bin/python -m compileall -q shared simulation coyote fighter_vtol x500
.venv/bin/python -m pytest -o addopts= -q
~~~

**Simulator isolation.** PX4 ran in a private network and process namespace, with loopback only, so it could not reach other hosts:

~~~bash
unshare --user --map-root-user --net --pid --fork --mount-proc
ip link set lo up
HEADLESS=1 PX4_SIM_MODEL=gz_x500 GZ_IP=127.0.0.1 GZ_PARTITION=wildlife_<session> "$PX4_BUILD/bin/px4" -w "$PX4_WORK"
~~~

VTOL used `PX4_SIM_MODEL=gz_standard_vtol`. The A0 pilot trial omitted `-w`, so it wrote to the default simulator parameter store. Codex restored the four changed values there and checked them afterwards.

**X500 PX4 shell setup:** `param set GF_MAX_HOR_DIST 150`, `param set GF_MAX_VER_DIST 40`, `param set GF_ACTION 3`, `param set RTL_RETURN_ALT 20`, `param show GF_*`, `param show RTL_RETURN_ALT`. Temporary settings were reset with `param reset <name>`.

**X500 client** (combined worktree): `"$PROJECT_PYTHON" -u -m simulation.mavsdk.waypoint_mission_flight --record-dir "$RECORD_DIR" --label <row>`. Idle ground station for A1, A2, A7a and their retries: `"$PROJECT_PYTHON" -u -m simulation.mavsdk.coyote_ground_sender`, with no grant or revoke typed.

**VTOL client:** `"$PROJECT_PYTHON" -u -m simulation.mavsdk.vtol_upload_check --plan-only` (C1), then the same without `--plan-only` (C2, C3). C2 simulator geofence: `GF_MAX_HOR_DIST=1500`, `GF_MAX_VER_DIST=120`, `GF_ACTION=3`. C3: fresh simulator, idle sender, `commander arm`.

| Row | Extra arguments / PX4 shell actions | ULog (`log/2026-12-21/`) | SHA-256 |
|---|---|---|---|
| A0 pilot | Trial run without `-w` (see above) | `16_33_06.ulg` | `2d5421b63ea5c23b3d03e3fd9cf56b0dbb6facefb40a2fd88361abe5823e016e` |
| A0 | — | `16_34_37.ulg` | `ed33173b7eeb8840901818cda690a98fcd6d8f686a975270c545a8136a1bb1bd` |
| A8 | `--inject-mission-budget-s 20` | `16_35_52.ulg` | `cff77fed138e8b2c4ba843440ddbc5af9651840d75f068cdac787f8c0a887a27` |
| A9 | Skipped (takeoff 13.02 s, longest later item 8.79 s) | none | — |
| A3 | `commander mode auto:loiter`, then `commander mode auto:rtl` | `16_36_51.ulg` | `7db2decce30fd79491104a605789c892b90fac0b358463e34d354450d87cbd8e` |
| A5 | `commander mode auto:rtl` | `16_37_48.ulg` | `8d4ed3009a35ec2b76ba964a08a691ef4a34795c06d6b5f0c0cdb84d3d1a7f43` |
| A4 | `commander mode posctl`; mission progress continued; then `commander mode auto:rtl` | `16_38_43.ulg` | `23b24f672b2a852ab1e03cae9c9a87b3f34017bc20e7824553deae623b9bedb6` |
| A1 | `commander arm` (started the kept mission) | `16_39_51.ulg` | `3ebd97c5b486ac261147af0255390b152826020197821d0c557a3c9507346b9a` |
| A2 (first) | `commander takeoff` (arrived while PX4 was still disarming) | none recorded | — |
| A6 | `param set SIM_BAT_MIN_PCT 10`, `param set SIM_BAT_DRAIN 30`, both reset afterwards | `16_41_17.ulg` | `c4fb3feec79edfbd4f7c4d2c27569ec0afcf90a175de88bd980822e2f9740a4e` |
| A7a | Idle sender; `mavlink stop -u 14580` at progress 2/5; then scripted RTL | `16_42_33.ulg` | `882443fee317cd3f6ed456fceb14a613eee7c769438ed80e9fe20ddc31780613` |
| A7b | No sender; `mavlink stop -u 14580` at progress 2/5; PX4 recovered on its own | `16_43_53.ulg` | `b6038a3417098eb505b6466ef19dac26e174abee8061e813f40c09b645cb5318` |
| A1-2 | Idle sender; `commander arm` | `16_47_49.ulg` | `b45080e2eb49c169febaad9027c99d8273cd76042f7652c1c8ceece08553ac49` |
| A2-2 | Idle sender; `commander takeoff`; recovered with `commander land` | `16_48_07.ulg` | `fc7752b37c5f020bec22bc7ea8afc260c25826c0af66fe1cfcffec00d66a8802` |
| C1 | `--plan-only` (no connection) | none | — |
| C2 | Upload attempt | none recorded | — |
| C3 | Fresh simulator, idle sender, `commander arm` | `16_48_40.ulg` | `774881f68f668a07269f3db7435d46f3ff8b37a623158ac02d3f0a7e5bfc2849` |

Codex reports checking these checksums after each log was closed, for the main suite. Not handed over: the console output.

**JSON run records** (`--record-dir`, schema `/2`, written by code `549821b`; manifest from Codex's third handoff, 2026-12-21). `outcome` is the script's own verdict as stored in each file; the files stay on the laptop.

| Label | File | `outcome` | SHA-256 |
|---|---|---|---|
| A0 (pilot) | `x500-flight-20261221T163309Z-A0-pass.json` | `pass` | `0397781803619a819e5b453e7d1b93761050602bc85b29630d439c8ba44c76a0` |
| A0 | `x500-flight-20261221T163440Z-A0-pass.json` | `pass` | `d6488a5026aae43e5e1c73be426461ae396b3ce796290e0cd8d9272dd3a61b6d` |
| A8 | `x500-flight-20261221T163546Z-A8-injected_fault_path_ok.json` | `injected_fault_path_ok` | `b324ac34a277da41138c0321478a5bbef1492225f849e06362729cee20fe24b6` |
| A3 | `x500-flight-20261221T163643Z-A3-fail.json` | `fail` | `39a9abfb807f440c184660e3ecabd5830d9f110976f38b9dbb755d57c8750ef0` |
| A5 | `x500-flight-20261221T163740Z-A5-fail.json` | `fail` | `3c8e0bb188d14c82bbd2c818970045a34a98ed5167e0cfaa4e3a7c889f97976b` |
| A4 | `x500-flight-20261221T163836Z-A4-fail.json` | `fail` | `ce11e23d1d703ddfb88308274d5f418911dae2a341f2c0046450885eb5586707` |
| A1 (first) | `x500-flight-20261221T163949Z-A1-refused_preflight.json` | `refused_preflight` | `6c1c1aa58f3623889096dfc20261a17699b28aefd0d6612f328c645f3556bb3d` |
| A6 | `x500-flight-20261221T164110Z-A6-pass.json` | `pass` | `4927afd350ebf9aca0d6d031434e9444f0603b87e154ccef936cac585bc5baa1` |
| A7a | `x500-flight-20261221T164241Z-A7a-fail.json` | `fail` | `8899042e45838c10453783daceb869574bdd7bb23a5a5f9a4e553ab38b0d448d` |
| A7b | `x500-flight-20261221T164356Z-A7b-fail.json` | `fail` | `fe90f080d9a25b00b2053a2131426ae9e4974ebb955a8f46bda9ac547b43bad6` |
| A1-2 | `x500-flight-20261221T164757Z-A1-2-refused_preflight.json` | `refused_preflight` | `d409b176baa80b3ad5f03f158175c9eb4c4e6093b8fa140766b8a1495cf97477` |
| A2-2 | `x500-flight-20261221T164813Z-A2-2-refused_preflight.json` | `refused_preflight` | `f0e3932dcfb217d349a44b31578f3e98fe72e7d4994612e48e472376888c8685` |

No JSON record exists for A9 (skipped), the first A2 attempt (no run) or C1–C3 (the VTOL script does not write one). Two outcomes are worth reading carefully:
- **A1 (first)** is `refused_preflight`: the companion refused correctly even though arming had started the mission PX4 had kept from an earlier run (finding 1). The run is still not a clean A1, because the vehicle was not in the state the row assumes.
- **A6** is `pass`: by the script's own rules the mission completed, returned, landed and disarmed. The low-battery warning did not change the outcome, which is why the row is recorded as inconclusive for PX4's battery reaction.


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
| A9 | — | **Skipped as the sheet says:** the takeoff item took 13.02 s and the longest later item 8.79 s, so no item budget sits between them | Skip allowed by the sheet. No outcome: the item-stall path is **not** shown |
| A3 | `commander mode auto:loiter` mid-mission | Monitor yielded to Hold; no companion follow-up | As expected |
| A5 | `commander mode auto:rtl` mid-mission | Monitor yielded to PX4 RTL; no companion follow-up | As expected |
| A4 | `commander mode posctl` mid-mission | Vehicle **stayed in MISSION**; no explicit PX4 refusal message captured. It then yielded to the scripted RTL | Inconclusive. Differs from 2026-11-01, when PX4 printed a refusal. JSON `fail` comes from the later RTL yield, so pilot takeover is still **not** shown |
| A1 (first) | `commander arm` before the script | **Arming started a mission PX4 had kept from an earlier run** before the script's check ran | Not a valid A1 run; see finding 1 |
| A1-2 | Fresh retry, armed on the ground | Preflight gate refused before upload (armed) | As expected |
| A2 (first) | `commander takeoff` | The command arrived while PX4 was still disarming after the previous recovery | Not a valid A2 run |
| A2-2 | Fresh retry, armed and airborne | Preflight gate refused before upload (armed and in the air) | As expected |
| A6 | `SIM_BAT_MIN_PCT 10`, `SIM_BAT_DRAIN 30` | Low battery was logged, but the mission still completed, returned and disarmed | Inconclusive. Neither expected outcome (preflight refusal, or PX4 low-battery reaction ending the monitor `px4_recovery_mode`) happened. JSON `pass` is the mission verdict, **not** a battery result |
| A7a | Idle ground sender running; `mavlink stop -u 14580` mid-mission | Monitor ended `telemetry_stale` after 2.1 s, no companion follow-up. After the scripted RTL started, **PX4 reported ground-station loss although the idle sender was still running** | Monitor as expected. The sheet's expectation that PX4 would see no ground-station loss was not met; see finding 3 |
| A7b | No other ground station; same command | Monitor ended `telemetry_stale` after 2.1 s, no follow-up. PX4 reported last-link loss, held about 5 s, then returned and disarmed on its own | As expected |

## 3. Fighter VTOL #49 (Part C, code `f3c812c`)

| Row | Observed (as reported) |
|---|---|
| C1 (`--plan-only`) | 29 mission items planned; no connection |
| C2 (upload/read-back) | Parameter check and disarmed/on-ground checks passed. Then MAVSDK `upload_mission()` returned **`INVALID_ARGUMENT`**. Read-back was never reached. **The simulator's stored mission contents are unknown** |
| C3 (fresh simulator, armed) | Refused the armed state before upload |

This is the first time the Fighter mission code reached PX4 VTOL SITL, and the upload did not pass. **Later the same day** a re-run with #59's raw-MAVLink upload passed upload and read-back; see the [addendum](#addendum-vtol-c2-re-run-with-the-raw-upload-59-same-day). Neither run armed, started or flew the mission.

## Findings

1. **A mission PX4 kept from an earlier run started on `commander arm` (first A1).** PX4 SITL keeps the last uploaded mission across script runs, and in this case arming started it. The checklist and run sheet assume arming in A1 leaves the vehicle on the ground. Before an A1-type step, clear the stored mission or put PX4 in Hold first. The run sheet and checklist note this observation (2026-12-22), but the procedure fix itself is still open. The companion's preflight gate still refused correctly on the clean retry.
2. **A4 and A6 did not exercise the paths they target.** POSCTL was not entered and no refusal was printed. The simulated battery drain did not end the mission. Pilot takeover and PX4's low-battery reaction stay unshown in SITL.
3. **A7a: PX4 reported ground-station loss while the idle `coyote_ground_sender` was running.** So in this setup the sender's link was not enough to keep PX4 from treating the flight script's link as its ground-station link. Which link PX4 counts, and whether QGC would behave differently, is still unknown. The companion side matched what was expected: `telemetry_stale` after 2.1 s and no command sent. The run-sheet and checklist expectations for A7a now cite this observation (2026-12-22); why PX4 reported the loss is still unknown.
4. **VTOL upload refused with `INVALID_ARGUMENT`.** *Resolved later the same day; see the addendum.* Source review then traced it to MAVSDK's `Mission` plugin putting coordinates on `DO_VTOL_TRANSITION`, which this PX4 build rejects. #59's raw upload passed. The candidates listed at the time, none confirmed then:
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
- The `Mission`-plugin VTOL upload reaches PX4 and is rejected (`INVALID_ARGUMENT`). The raw upload passed later; see the addendum.

## What this does not establish

- Pilot takeover (A4), PX4's low-battery reaction (A6), the item-stall path (A9 skipped), and QGC behaviour on link loss. A4's `fail` and A6's `pass` records are not results for these paths.
- Anything checked against the raw files: Claude has not reviewed the JSON records, console output or ULogs; the names, outcomes and checksums above are as Codex handed them over.
- A second machine, a byte-checked merged revision (`549821b` is local; see the configuration row for its equivalence to main `e7f7d49`), or any bench or flight evidence. (A VTOL read-back was shown later the same day; see the addendum. The VTOL mission was never flown.)

## Addendum: VTOL C2 re-run with the raw upload (#59), same day

Codex re-ran checklist row C2 on the laptop after the `INVALID_ARGUMENT` diagnosis, using #59's raw-MAVLink upload. Transcribed from its handoff; the ULog stays on the laptop.

| Item | Value |
|---|---|
| Code | #59 head `fa83ccca5446e6b765c5fdc72641f966f2c67a8d`; ruff and compileall passed, 1068 pytest tests passed |
| PX4 / Gazebo | `6041c961dd619b08f9a726a4052b1fadf1f98e94`, fresh `gz_standard_vtol`; Gazebo Sim 8.15.0 |
| Isolation | Loopback-only WSL network namespace, as for the morning runs |
| Command | `"$PROJECT_PYTHON" -u -m simulation.mavsdk.vtol_upload_check` (simulator geofence `GF_MAX_HOR_DIST` 1500, `GF_MAX_VER_DIST` 120, `GF_ACTION` 3) |
| ULog | `log/2026-12-21/19_25_50.ulg`, SHA-256 `de15f7f00882851fd1d76c4d55fc94a477adcd6cfba74905fc0af7262ba1013c` |
| Exit | The script exited on its own with status 0. The mission was never armed or started |

Script output, verbatim:

~~~text
Connecting to PX4 SITL at udpin://127.0.0.1:14540 ...
Home 47.3979707, 8.5461646
PX4 parameters read (read-only): {"FW_AIRSPD_MAX": 20.0, "FW_AIRSPD_MIN": 10.0, "FW_AIRSPD_TRIM": 15.0, "FW_R_LIM": 50.0, "GF_ACTION": 3, "GF_MAX_HOR_DIST": 1500.0, "GF_MAX_VER_DIST": 120.0, "NAV_LOITER_RAD": 80.0, "RTL_RETURN_ALT": 60.0, "VT_B_DEC_MSS": 2.0, "VT_TYPE": 2}
Disarmed and on the ground (re-checked); uploading ...
PASS: 31 VTOL mission items (raw MAVLink) uploaded and read back unchanged, including both transitions (mission not started).
~~~

PX4 console from client launch until 10 s after it exited: `INFO [mavlink] partner IP: 127.0.0.1`, `INFO [commander] Ready for takeoff!`, `INFO [tone_alarm] notify positive`. **No mission or feasibility warning appeared.**

**What this establishes.** With PX4 `6041c961`, one `gz_standard_vtol` session accepted the 31 raw items #59 builds. That includes both `DO_VTOL_TRANSITION` items carrying only the target state, plus plain `NAV_TAKEOFF` and `NAV_LAND`. PX4 returned every compared field unchanged: count, order, command, frame, position, altitude, hold time and transition state. This supports the source-review diagnosis that the morning's `INVALID_ARGUMENT` came from MAVSDK's `Mission` plugin putting coordinates on the transition items. It also answers the open question about `NAV_TAKEOFF`/`NAV_LAND` on a VTOL for this window: PX4 printed no warning.

**What it does not establish.** That PX4 would fly the mission as planned: nothing was armed, no transition was executed, and no params beyond those compared were checked. It also says nothing about a second machine or PX4 build, or about the real Fighter airframe. Every Fighter number is still a placeholder (issue #2).
