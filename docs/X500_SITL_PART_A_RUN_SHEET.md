# X500 SITL run sheet: checklist Part A in one ordered session

**Status: plan, run once.** This sheet was followed once on the owner's laptop on 2026-12-21 ([2026-12-21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md); local code equivalent to main `e7f7d49`). The "expected" lines below are still the plan, not results. Where the run differed, a dated **Observed 2026-12-21** note says so and links the record. The procedure fixes those notes point to are still open. In priority order:
1. **A7a:** which link PX4 counts as its ground station (step 6).
2. **A1/A2:** clear or replace PX4's stored mission first (step 4). No clear command has been verified in this SITL yet; do not add one until it has.
3. **A4:** a SITL way to enter a pilot mode (step 3).
4. **A6:** a battery test that triggers PX4's own reaction (step 5). This is the X500 part of the [SITL session checklist](../simulation/mavsdk/SITL_SESSION_CHECKLIST.md) (Part A, rows A0–A9) put in the order to run it on the laptop, with every command written out and the expected observation for each step. The checklist stays the source for *why* each row exists; this sheet is for *doing* it. If the two disagree, the checklist and the code on `main` win and this sheet gets fixed.

It adds no code and changes no script. Every command below runs an existing loopback-only SITL entry point (`waypoint_mission_flight`, and in step 4 `coyote_ground_sender`, used only as an idle ground station) or types into the PX4 SITL shell.

Boundaries (same as the checklist):

- Simulation only: `HEADLESS=1 make px4_sitl gz_x500` on the laptop. Do not connect a real aircraft, radio, serial port or MAVLink bridge.
- Do not disable arming checks, safety checks or failsafes. The only PX4 parameters changed are simulator settings (`SIM_BAT_*`), the SITL geofence (`GF_*`, which *enables* a PX4 limit) and the SITL RTL altitude. They are reset in step 7.
- An "expected" line is what the unit-tested code should do. A different result is a result: write it down, do not change code or parameters mid-session to make a row match.

How sure each command is:

- *(seen 2026-11-01)*: worked, or was refused in the way noted, in the [November 1 afternoon run](SITL_VALIDATION_2026-11-01_FAILURE_PATHS.md) at PX4 `6041c961`.
- *(seen 2026-11-08)*: observed in the [November 8 laptop run](SITL_VALIDATION_2026-11-08_LAPTOP.md).
- *(unverified)*: from PX4 documentation or memory, never run on this setup.

## 1. Setup (about 10 minutes)

Terminal 2 (project):

~~~bash
cd ~/src/Wildlife-Drone-Program
git fetch origin && git checkout main && git pull --ff-only
source .venv/bin/activate
pip install -e ".[dev,sim]" -c simulation/mavsdk/constraints-validated.txt
pytest -q                                         # expect: all passed
git log -1 --oneline                              # record (R1)
git status --porcelain --untracked-files=no       # expect: no output; record if not
git -C ~/src/PX4-Autopilot rev-parse HEAD         # record (R2)
gz sim --version | head -1                        # record (R3)
mkdir -p sitl_runs
~~~

Terminal 1 (PX4):

~~~bash
cd ~/src/PX4-Autopilot
HEADLESS=1 make px4_sitl gz_x500
~~~

Expect `Startup script returned successfully`, then the `pxh>` prompt. Then, in terminal 1:

~~~text
param set GF_MAX_HOR_DIST 150
param set GF_MAX_VER_DIST 40
param set GF_ACTION 3
param set RTL_RETURN_ALT 20
param show GF_*
param show RTL_RETURN_ALT
~~~

Expect the four values echoed back (record them as R4). These are **simulator settings** at or above the X500 SITL companion limits (100 m horizontal, 30 m vertical), not values for a real aircraft *(parameter names and `GF_ACTION` numbering unverified on this build)*. Whether `param set` values survive a PX4 restart in this SITL setup is *(unverified)*: **after every restart below, run the two `param show` lines again** and re-set anything that came back at its default.

After every run, in terminal 2, record the newest ULog:

~~~bash
ls -t ~/src/PX4-Autopilot/build/px4_sitl_default/rootfs/log/*/*.ulg | head -1 | xargs sha256sum
~~~

Between runs: wait until terminal 1 shows the vehicle landed and disarmed (for example `Disarmed by landing`) before starting the next run. After a script exits mid-flight, PX4's own data-link-loss failsafe has brought the vehicle home every time so far *(seen 2026-11-01)*; let it finish.

## 2. Nominal and injected-fault runs (no PX4 interaction)

| Step | Terminal 2 | Terminal 1 | Expected observation | JSON `outcome` |
|---|---|---|---|---|
| 2.1 = **A0** | `python -m simulation.mavsdk.waypoint_mission_flight --record-dir sitl_runs --label A0` | nothing | `Mission of ... items verified; arming (PX4 checks enabled) ...`, `Mission start requested; monitoring ...`, `Monitor: completed`, `Requesting PX4 RETURN_TO_LAUNCH ...`, `Return watch: landed`, `PASS`. The `Mission trace` summary lists `item durations` | `pass` |
| 2.2 = **A8** | `python -m simulation.mavsdk.waypoint_mission_flight --inject-mission-budget-s 20 --record-dir sitl_runs --label A8` | nothing | Banner `SITL FAULT INJECTION ...`; about 20 s after `MISSION mode first reported`: `Monitor: ended mission_timeout`, `Requesting PX4 RETURN_TO_LAUNCH ...`, `Return watch: landed`, `INJECTED FAULT PATH OK` | `injected_fault_path_ok` |
| 2.3 = **A9** | `python -m simulation.mavsdk.waypoint_mission_flight --inject-item-budget-s N --record-dir sitl_runs --label A9` | nothing | `Monitor: ended item_stalled`, RTL requested, `Return watch: landed`, `INJECTED FAULT PATH OK` | `injected_fault_path_ok` |

Choosing N for A9: read `item durations` from the A0 summary (or the `lines` in `sitl_runs/*A0*.json`). Pick N **longer than the takeoff item and shorter than the longest 20 m leg**, rounded to whole seconds. Record which items and values you used. If no such N exists (takeoff item as long as a leg), skip A9 and record the durations; that is the answer. *Observed 2026-12-21: skipped this way (takeoff item 13.02 s, longest later item 8.79 s). That is a skip with no outcome, not a pass; the item-stall path is still not shown in SITL.*

If A0 does not print `PASS`, do not continue to the failure rows until the reason is written down: the failure rows are only meaningful against a working nominal run. If A8 or A9 end with the mission finished first or the vehicle still climbing, record the trace and stop that row; do not try other budgets beyond one retry (label `A8-2` / `A9-2`).

## 3. Mid-mission mode changes (type in terminal 1 after waypoint 1 or 2)

Start each run in terminal 2; type the terminal 1 command once terminal 2 prints `Mission start requested; monitoring ...` **and** the trace shows mission progress past item 1.

| Step | Terminal 2 | Terminal 1, mid-mission | Expected observation | JSON `outcome` | Then (terminal 1) |
|---|---|---|---|---|---|
| 3.1 = **A3** | `... waypoint_mission_flight --record-dir sitl_runs --label A3` | `commander mode auto:loiter` *(seen 2026-11-01)* | `Monitor: ended mode_changed`, `No follow-up command: ...`, `FAIL` (expected) | `fail`, `rtl_requested` false | `commander mode auto:rtl`; wait for landed and disarmed |
| 3.2 = **A5** | `... --label A5` | `commander mode auto:rtl` *(seen 2026-11-01)* | `Monitor: ended px4_recovery_mode`, `No follow-up command: ...`, `FAIL`; PX4 returns and lands on its own | `fail`, `rtl_requested` false | wait for landed and disarmed |
| 3.3 = **A4** | `... --label A4` | `commander mode posctl` | Expected PX4 refusal of POSCTL with no RC/joystick *(seen 2026-11-01)*; record its exact message. If PX4 accepts it: `Monitor: ended pilot_takeover`, no follow-up | `fail` | `commander mode auto:rtl` (the monitor then ends `px4_recovery_mode` if it was still running) |

(`...` = `python -m simulation.mavsdk.waypoint_mission_flight`.)

> **Observed 2026-12-21 ([2026-12-21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md)):** in A4 the only command tried was `commander mode posctl` (mid-mission, at the PX4 shell). PX4 neither entered POSCTL nor printed a refusal in the lines handed over; the mission continued until the scripted RTL. The JSON `fail` comes from that RTL yield, so **pilot takeover is still not shown**. This row needs a different way to put PX4 in a pilot mode in SITL (open).

## 4. Preflight refusals (need a ground station for `commander arm`)

PX4 refused `commander arm` / `commander takeoff` from the shell with no ground station connected *(seen 2026-11-01)*. On November 8, with `coyote_ground_sender` connected on the ground port 14550 (and the Coyote watch connected on the onboard port), `commander arm` and `commander takeoff` were accepted *(seen 2026-11-08)*. Whether the sender alone is enough is *(unverified)*: if PX4 still refuses to arm, record its message, try QGroundControl if available, otherwise skip A1/A2. The sender is used here **only for the ground-station heartbeat MAVSDK sends while it is connected**: it sends nothing else unless `g` or `r` is typed. **Do not type `g` or `r` in it.** QGroundControl connected to the SITL works instead, if it is available.

Terminal 3:

~~~bash
cd ~/src/Wildlife-Drone-Program && source .venv/bin/activate
python -m simulation.mavsdk.coyote_ground_sender
~~~

| Step | Terminal 1 first | Terminal 2 | Expected observation | JSON `outcome` | Then |
|---|---|---|---|---|---|
| 4.1 = **A1** | `commander arm` | within about 10 s: `... --label A1` | Preflight gate refuses **before upload** (armed vehicle); nothing sent; no `Mission start requested` line. PX4 may auto-disarm on its own (`Disarmed by auto preflight disarming`, *seen 2026-11-08*); if it disarmed before the script's check, the script continues normally: stop it with Ctrl+C (`interrupted`) and retry once as `A1-2`, starting the script sooner | `refused_preflight` | nothing; confirm disarmed |
| 4.2 = **A2** | `commander takeoff`; wait until it hovers | `... --label A2` | Preflight gate refuses (armed and in the air); no upload | `refused_preflight` | `commander land`; wait for landed and disarmed |

> **Observed 2026-12-21 ([2026-12-21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md), finding 1):** the first A1 was not valid. `commander arm` started a mission PX4 had kept from an earlier run, although the companion still recorded `refused_preflight`. The first A2 was also not valid: `commander takeoff` arrived while PX4 was still disarming. The clean retries A1-2 and A2-2 refused as expected. Until the procedure is fixed, make sure PX4 holds no mission (or is in Hold) before A1/A2, and wait for disarm before the next command. The exact PX4 shell command for clearing the mission is not verified here.

Quit the sender with `q` + Enter in terminal 3. Record whether PX4 printed anything about the ground station when it quit.

## 5. Low battery (A6; restart PX4 afterwards)

Terminal 1, before the script *(unverified semantics of both parameters)*:

~~~text
param set SIM_BAT_MIN_PCT 10
param set SIM_BAT_DRAIN 30
~~~

| Step | Terminal 2 | Expected observation | JSON `outcome` |
|---|---|---|---|
| 5.1 = **A6** | `... --label A6` | Either the preflight gate refuses (battery below the 40 % companion placeholder), or PX4's own low-battery reaction starts mid-mission and the monitor ends `px4_recovery_mode` with no follow-up. Record every PX4 battery message in terminal 1 | `refused_preflight` or `fail` |

> **Observed 2026-12-21 ([2026-12-21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md)):** PX4 logged low battery, but the mission completed, returned and disarmed. The JSON `outcome` is `pass`, which neither expected outcome predicts. That `pass` is the mission verdict, **not** a battery result, so PX4's low-battery reaction is still not shown (open).

Then in terminal 1: `param reset SIM_BAT_MIN_PCT`, `param reset SIM_BAT_DRAIN`, Ctrl+C, and start PX4 again (`HEADLESS=1 make px4_sitl gz_x500`). Re-check the geofence and RTL values (step 1).

## 6. Link loss (A7a, A7b; restart PX4 after each)

Two different events, which must not be assumed to end the same way (audit 2026-12-21):

- **Companion telemetry stale while a ground station still sees PX4 (A7a).** The companion's link goes quiet, but PX4 still has a ground station, so PX4's data-link-loss failsafe should **not** trigger. The monitor ends `telemetry_stale` and sends nothing; PX4 is expected to keep flying the uploaded mission on its own (then Hold at the end) with no companion watching. Nothing recovers the vehicle automatically in this case; you do (`commander mode auto:rtl`).
- **Loss of the last ground station (A7b).** In this SITL setup the flight script's MAVSDK connection is the only ground station when nothing else is connected *(seen 2026-11-01: "Connection to ground station lost" when the script exited)*. Stopping its link is then also PX4's data-link loss, and PX4's own reaction (`NAV_DLL_ACT`) is expected after its delay.

Which link PX4 treats as "the ground station" in each case is *(unverified)*; that is what these two rows observe.

> **Observed 2026-12-21 ([2026-12-21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md), finding 3):** A7b behaved as expected. In A7a the monitor ended `telemetry_stale` after 2.1 s with no follow-up, as expected. But **PX4 reported ground-station loss although the idle sender was running** (after the scripted RTL started), so the expectation "no failsafe" above did not hold in this setup. Why is not known.

| Step | Before | Terminal 2 | Terminal 1, mid-mission | Expected observation | JSON `outcome` |
|---|---|---|---|---|---|
| 6.1 = **A7a** | Terminal 3: `python -m simulation.mavsdk.coyote_ground_sender` (idle ground station on 14550; do not type `g`/`r`), or QGC connected | `... --label A7a` | `mavlink stop -u 14580` *(unverified; 14580 is the onboard link PX4 printed on 2026-11-01 and 2026-11-08)* | About 2 s later: `Monitor: ended telemetry_stale`, no follow-up. Record whether PX4 prints any link-loss or failsafe message (expected: none) and what the vehicle does next (expected: continues the mission). Then `commander mode auto:rtl` and wait for landed and disarmed | `fail` (record if `error`) |
| 6.2 = **A7b** | Restart PX4; re-check step 1 values; **no** ground sender or QGC | `... --label A7b` | `mavlink stop -u 14580` | About 2 s later: `Monitor: ended telemetry_stale`, no follow-up. PX4 is expected to report losing its ground station and start its data-link-loss reaction after its delay; record the messages, the delay and the reaction | `fail` (record if `error`) |

If `mavlink stop` is refused or stops a different link, record the message and skip the row.

The checklist's single A7 row is A7b here; A7a was added after the 2026-12-21 audit and is not in the checklist yet.

Then Ctrl+C in terminal 1 and restart PX4 if you continue; otherwise go to step 7.

## 7. Reset and wrap up

Terminal 1 (if PX4 is running):

~~~text
param reset GF_MAX_HOR_DIST
param reset GF_MAX_VER_DIST
param reset GF_ACTION
param reset RTL_RETURN_ALT
~~~

Terminal 2:

~~~bash
ls sitl_runs/
python -c "import json,glob; [print(f, json.load(open(f))['label'], json.load(open(f))['outcome']) for f in sorted(glob.glob('sitl_runs/*.json'))]"
~~~

The second line only prints each record's label and outcome so you can compare against the table below; it reads local files and connects to nothing.

## 8. Record sheet (fill in, send back)

Template for a session. The 2026-12-21 results are in the [2026-12-21 record](SITL_VALIDATION_2026-12-21_LAPTOP.md), not in this table. A9 skipped and the inconclusive A4/A6 are recorded there as such, not as passes.

| Row | Label(s) run | Expected `outcome` | Observed `outcome` | ULog name and SHA-256 | PX4 lines around the event (verbatim) | Matches expected? Notes |
|---|---|---|---|---|---|---|
| R1–R4 | — | — | commit: / PX4: / Gazebo: / GF and RTL values: | — | — | `git status` clean? |
| A0 | | `pass` | | | | |
| A8 | | `injected_fault_path_ok` | | | | |
| A9 | | `injected_fault_path_ok` (N = ) | | | | |
| A3 | | `fail` (`mode_changed`) | | | | |
| A5 | | `fail` (`px4_recovery_mode`) | | | | |
| A4 | | `fail` (POSCTL refused, then `px4_recovery_mode`) | | | | |
| A1 | | `refused_preflight` | | | | |
| A2 | | `refused_preflight` | | | | |
| A6 | | `refused_preflight` or `fail` | | | | |
| A7a | | `fail` (`telemetry_stale`); PX4: no failsafe expected, but on 2026-12-21 PX4 reported ground-station loss (see note in step 6) | | | | |
| A7b | | `fail` (`telemetry_stale`); PX4: data-link-loss reaction | | | | |

Send back: the `sitl_runs/*.json` files, this filled table, and the terminal 1 lines around each event. The JSON record does not contain the PX4/Gazebo versions, the ULog, its checksum or the PX4 console, so R1–R4 and the ULog column are still needed by hand. The result becomes a new dated `docs/SITL_VALIDATION_<date>.md` record, then [VALIDATION.md](VALIDATION.md) and [STATUS.md](STATUS.md) are updated; the raw ULogs and run files stay outside Git.

## What a completed sheet would and would not establish

- **Would:** one simulator observation, on one laptop and PX4 revision, of the X500 flight layer's nominal path, its two time-budget RTL proposals, and its yield/refusal paths, compared row by row with what the code was written to do.
- **Would not:** anything about the real X500, its PX4 parameters, a real RC pilot takeover, a real stall or timeout (A8/A9 only shorten the companion's budget), a second machine, or bench or flight evidence.
