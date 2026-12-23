# X500 multirotor flight layer

Waypoint-autonomy code exercised first on the X500 (owner decision 2026-10-21: no Jetson, perception or AI logic on the X500). Code is aircraft-agnostic; per-aircraft numbers are passed in as settings so Coyote can reuse it. It stays here, not in `shared/`, until it has SITL evidence (shared-code rule in [ARCHITECTURE.md](../../docs/ARCHITECTURE.md)).

## Settings: SITL placeholders vs real-aircraft profile

The numbers the SITL scripts use live in [`settings.py`](settings.py) and [`monitor_settings.py`](monitor_settings.py) and are **SITL development placeholders**. They are not a real-X500 configuration and are not copied into one.

[`aircraft_profile.py`](aircraft_profile.py) (aircraft-agnostic) builds the same settings objects (`MultirotorMissionLimits`, `PreflightLimits`, a `MonitorSettings` factory, `ReturnSettings`) from a mapping of 15 `ModelInput`s, each with a value, a source and a reference. It refuses, listing every reason, until each field has a finite value, a reference (decision date, bench record or log name) and a source of an accepted kind:

| Fields | Accepted sources |
|---|---|
| Mission limits (ceiling, floor, distance from home, speed, waypoint count), preflight battery minimum | owner choice (still checked against PX4 at run time by `px4_limits`) |
| Telemetry silence limit (shared by preflight, mission monitor and return watch) | owner choice, bench or flight measurement |
| Mission-monitor and return-watch time budgets | owner choice or flight measurement |
| `usable_flight_time_s` (takeoff → landing battery reserve, this airframe, pack and payload) | flight measurement only |

SITL placeholders and catalogue claims are never accepted. It also refuses when the existing `validate()` rules fail, and when `max_mission_time_s + max_return_time_s` exceeds `usable_flight_time_s` (a consistency check between inputs, not an endurance claim).

[`x500_real_profile.py`](x500_real_profile.py) holds the real-X500 inputs: **all 15 are empty**, each with a note on what evidence fills it. The battery pack (owner-purchased Tattu 4S 5200 mAh 35C LiPo, XT60, 2026-12-23) and the Holybro catalogue claim (about 18 min hover on 5000 mAh, no payload) are recorded there as reference facts only; the claim cannot fill `usable_flight_time_s`. No script uses this profile: a real-aircraft entry point is an owner decision and is not implemented.

**Evidence status:** unit-tested only (`tests/test_x500_aircraft_profile.py`). No real-X500 value has been filled in.

## `mission_monitor.py`

Deterministic classifier for a waypoint mission that PX4 is already flying. It never commands the vehicle. Feed it timestamped samples of flight mode, armed, in-air and MAVSDK `mission_progress` (`current`, `total`); call `check(now)` periodically so silence is detected.

| Outcome | Trigger | Recommendation |
|---|---|---|
| `COMPLETED` | Final item reached (`current == total`) in `MISSION`/`HOLD`, armed, after observed airborne state | none |
| `PILOT_TAKEOVER` | Any pilot mode | none — companion yields |
| `PX4_RECOVERY_MODE` | `RETURN_TO_LAUNCH` or `LAND` (commanded or failsafe) | none — never fight PX4 |
| `MODE_CHANGED` | Any other mode before completion (e.g. `HOLD`, `OFFBOARD`). Exception: `HOLD` while airborne on the last item (`current == total - 1`) waits up to `completion_grace_s` (X500 SITL placeholder 3 s) for progress to report completion, because PX4 SITL switched to HOLD before final-item progress on 2026-11-01 | none |
| `DISARMED` / `LANDED_EARLY` / `NEVER_AIRBORNE` | Vehicle state inconsistent with an incomplete mission | none |
| `MISSION_CHANGED` / `PROGRESS_REGRESSED` | Item total differs from the uploaded count, item index beyond total, or index goes backwards | none |
| `START_TIMEOUT` | Armed `MISSION` mode not reported within the start budget | none |
| `TELEMETRY_STALE` | No valid sample within the age limit (malformed samples do not count) | none — PX4 link-loss failsafe owns the aircraft |
| `ITEM_STALLED` / `MISSION_TIMEOUT` | Still in `MISSION` but an item or the whole mission exceeds its time budget | *proposes* `RETURN_TO_LAUNCH`; caller decides, PX4 flies it |

Terminal outcomes are sticky; create a new monitor per attempt. `tighten_time_budgets` returns a copy of the settings with a shorter item and/or mission budget for SITL fault injection; it refuses any value that would lengthen a budget, is not a positive finite number, or puts the item budget above the mission budget (unit-tested only). X500 timing values in [`monitor_settings.py`](monitor_settings.py) (10 s start, 60 s per item, 300 s mission, 2 s telemetry age) are **model inputs / SITL development placeholders**, not measurements or PX4 parameters.

**Evidence status:** unit-tested only (`tests/test_x500_mission_monitor.py`); mode names checked against MAVSDK-Python 3.17.2 `FlightMode` without a vehicle. One nominal SITL run reached `COMPLETED` at item 5/5 ([SITL record 2026-11-01](../../docs/SITL_VALIDATION_2026-11-01.md)). The specific modes reported during takeoff and after the last item, and the `mission_progress` values at start, were not printed and remain unobserved. No hardware, bench or flight evidence.

## `preflight.py`

Companion-side readiness gate run by both SITL mission scripts before upload, and by the flight script again immediately before arm. It reads one value each of armed, in-air, battery and health (read-only) and refuses, sending nothing, unless the vehicle is **disarmed and on the ground**, battery is at or above the companion minimum, and every PX4 health flag (gyro/accel/mag calibration, local/global/home position, `is_armable`) is True. Missing, malformed or non-boolean readings refuse; all reasons are reported together. This stops the scripts from replacing a mission on a vehicle that is already armed or flying. It only withholds requests: PX4 arming checks stay enabled and authoritative, and passing the gate does not make PX4 arm.

X500 values in [`settings.py`](settings.py) (40 % battery, set by the owner on 2026-10-31; 2 s telemetry age) are **model inputs / SITL development placeholders**; the battery figure is not a reserve calculation and must stay at or above the PX4 battery failsafe thresholds.

**Evidence status:** unit-tested only (`tests/test_x500_preflight.py`, plus gate cases in `tests/test_x500_mission_telemetry.py`). MAVSDK-Python 3.17.2 `Health`/`Battery` field names and the 0-100 `remaining_percent` scale were checked against the installed package without a vehicle. In one SITL run it passed in both scripts and before arm, so PX4 SITL reported every flag True and battery ≥ 40 % once home was valid ([SITL record 2026-11-01](../../docs/SITL_VALIDATION_2026-11-01.md)). Refusal paths are unit-tested only.

## `px4_limits.py`

Read-only check, run by the flight script after the first preflight gate and before upload, that the companion limits sit inside the PX4 parameters they rely on. It reads `GF_MAX_HOR_DIST`, `GF_MAX_VER_DIST`, `GF_ACTION`, `MPC_XY_VEL_MAX`, `BAT_LOW_THR` and `RTL_RETURN_ALT` once and refuses, sending nothing, if the companion distance-from-home or ceiling is above an *enabled* PX4 geofence limit, the companion max speed is above `MPC_XY_VEL_MAX`, the companion battery minimum is below `BAT_LOW_THR`, or any value is unreadable, missing, non-numeric or out of range. Equal values pass. A disabled PX4 geofence limit (`0`, the PX4 default) also refuses, and so does any `GF_ACTION` other than Hold (2), Return (3) or Land (5) (owner decision 2026-11-06: no PX4 backstop, no mission). Terminate (4) refuses too; whether it is acceptable on a real aircraft is not decided. It also refuses when `RTL_RETURN_ALT` is above an enabled `GF_MAX_VER_DIST`: every mission ends with a PX4 RTL request, and PX4 RTL climbs to that altitude (PX4 default 60 m, above the 40 m SITL fence) before returning, so the return would fly into PX4's own fence. The `RTL_CONE_ANG` reduction near home is not modelled (worst case), and the return altitude is deliberately not compared with the companion ceiling (owner decision 2026-11-12: a higher return is preferred, as long as it stays inside the enabled PX4 vertical fence). The SITL session checklist sets a simulator geofence before each run. The check never sets a parameter, and passing it does not mean PX4 is tuned for an aircraft, only that the companion limits do not contradict it.

**Evidence status:** unit-tested only (`tests/test_x500_px4_limits.py`, plus refusal cases in `tests/test_x500_mission_telemetry.py`). Parameter names and units come from PX4 documentation and were **not** checked against the SITL PX4 build (`6041c961`); a renamed parameter makes the check refuse. Not yet run in PX4 SITL.

## `mission_trace.py`

Read-only record of what the companion received during a monitored mission, added because the 2026-11-01 SITL runs printed only the final monitor result: the modes reported during takeoff and after the last item, the `mission_progress` values at start, per-item times and stream rates were never observed, and the final-HOLD race was diagnosed from PX4's console instead of the script. `MissionTrace` prints one line for every change in flight mode, armed, in-air, mission progress and monitor state, timed relative to the `start_mission` request (`pre-start` before it). On exit, including refusals and exceptions after the telemetry subscription, it prints a summary with each stream's count, mean rate and largest gap; item durations (the item current at the start request is timed from the request, so takeoff counts toward it); time to `MISSION` mode, `in_air` and the final item; and the margin against each monitor placeholder in use (`EXCEEDS PLACEHOLDER` when an observation is larger). The trace never commands, never changes what the monitor sees and never decides pass/fail. A failing observer is disabled and reported (`Trace stopped early: ...`) instead of stopping telemetry. It is fed by an optional observer hook on `MissionTelemetryCombiner` and an optional `on_status` hook on `run_monitor`.

Its numbers are observations from one run, not validated limits; changing a placeholder from them is a separate, reviewed change. **Evidence status:** unit-tested only (`tests/test_x500_mission_trace.py`), with fake clocks and the in-memory fake vehicle. It has not run in PX4 SITL.

## `return_monitor.py`

Read-only watch of PX4's return and landing after the flight script requests `RETURN_TO_LAUNCH`. Before this, the script only waited for `in_air` to become False, so it could not tell a normal return apart from PX4 ignoring the request, a pilot takeover, PX4 leaving RTL, a vehicle left armed on the ground or a dead link. `ReturnLandingMonitor` is fed the same combined telemetry as the mission monitor (via `run_monitor`) and ends in one of:

| Outcome | Trigger |
|---|---|
| `LANDED` (pass) | PX4 reported `RETURN_TO_LAUNCH` or `LAND` after the request, then on the ground, then disarmed |
| `RETURN_NOT_ACCEPTED` | Still `MISSION`/`HOLD` after `accept_timeout_s` |
| `PILOT_TAKEOVER` | Any pilot mode, in any state |
| `MODE_CHANGED` | Airborne in a mode other than RTL/LAND after PX4 entered RTL/LAND, or a mode other than MISSION/HOLD/RTL/LAND before it |
| `DISARMED_IN_AIR` / `LANDED_WITHOUT_RETURN` | Disarmed while airborne; on the ground before PX4 reported RTL/LAND |
| `LANDED_NOT_DISARMED` | On the ground but still armed after `disarm_timeout_s` |
| `RETURN_TIMEOUT` / `TELEMETRY_STALE` | Not landed and disarmed within `max_return_time_s`; no valid sample within the age limit |

It never commands and never recommends: no retry, no LAND, no disarm. On the ground the mode is ignored (PX4's post-landing mode is unobserved); `in_air` going True again before disarm returns to the returning state. The flight script's PASS now also requires `LANDED` (landed **and** disarmed). X500 values in [`monitor_settings.py`](monitor_settings.py) (5 s accept, 120 s return — the former landing timeout — 10 s disarm, 2 s telemetry age) are **model inputs / SITL development placeholders**; PX4's own auto-disarm (`COM_DISARM_LAND`) is not read.

**Evidence status:** unit-tested only (`tests/test_x500_return_monitor.py`, plus fake-vehicle cases in `tests/test_x500_mission_telemetry.py`). Not yet run in PX4 SITL; the modes PX4 reports during RTL descent and after landing, and the disarm delay, are unobserved.

## `mission_telemetry.py`

Connects the monitor to MAVSDK. `MissionTelemetryCombiner` keeps the latest flight mode, armed, in-air and `mission_progress` values and builds one `MissionSample` stamped with the **oldest** of the periodic streams (mode, armed, in-air), so one silent stream makes the monitor report `TELEMETRY_STALE`. Mission progress is latched and required once but does not set the age, because MAVSDK may report it only when it changes. No sample is produced until every stream has reported; samples older than the start request are not fed; out-of-order updates are dropped. `subscribe_mission_telemetry` runs one read-only task per stream and records a stream that ends or fails. `run_monitor` feeds new samples and periodic checks until the monitor is terminal.

`follow_up_request` decides whether the ground script may *request* PX4 `RETURN_TO_LAUNCH` after the monitor ends: only after `COMPLETED` or a monitor RTL recommendation (`ITEM_STALLED`/`MISSION_TIMEOUT`), and only while fresh, valid telemetry still shows an armed, airborne vehicle in `MISSION`/`HOLD`. Pilot modes, PX4 `RETURN_TO_LAUNCH`/`LAND`, stale or invalid telemetry and every other end reason get no request.

[`simulation/mavsdk/waypoint_mission_flight.py`](../../simulation/mavsdk/waypoint_mission_flight.py) is the SITL entry point that uses it: loopback endpoint guard and waypoint-limit check before connecting, then health → home → preflight gate → PX4 limit check → upload/read-back → preflight gate → arm (PX4 arming checks stay enabled) → `start_mission` → monitor → RTL request if allowed → return watch (RTL/LAND, landed, disarmed). Run from the repository root with `gz_x500` SITL already running:

~~~bash
python -m simulation.mavsdk.waypoint_mission_flight
~~~

**SITL fault injection.** `--inject-mission-budget-s S` and/or `--inject-item-budget-s S` shorten the monitor's time placeholders for one run so a normal simulated mission ends `MISSION_TIMEOUT` or `ITEM_STALLED`, the only endings where the script requests RTL because of a fault. Before this, that path could not be reached in SITL without editing code (checklist "Not covered"). Longer-than-placeholder or invalid values are refused before connecting; PX4 parameters are untouched. Such a run never prints PASS: it prints `INJECTED FAULT PATH OK` only if the monitor ended `ITEM_STALLED` or `MISSION_TIMEOUT` with the RTL proposal, the RTL was requested and the return watch saw RTL/LAND, landing and disarm. Rows A8/A9 of the [SITL checklist](../../simulation/mavsdk/SITL_SESSION_CHECKLIST.md). **Unit-tested only** with the fake vehicle; not yet run in PX4 SITL.

~~~bash
python -m simulation.mavsdk.waypoint_mission_flight --inject-mission-budget-s 20
~~~

**Run record.** `--record-dir DIR [--label A3]` writes one JSON file per run ([`flight_record.py`](../../simulation/mavsdk/flight_record.py)), also on refusal, error or Ctrl+C: git commit and tracked-file changes, mission file sha256, the companion settings in use, the PX4 limit parameters read, monitor and return-watch results, every trace and status line, and the verdict (`pass`, `fail`, `injected_fault_path_ok`, `refused_preflight`, `refused_px4_limits`, ...). It sends nothing and reads nothing extra from the vehicle; PX4/Gazebo versions, ULog checksum and PX4 console are listed in the record as not captured. A failed write prints a warning and never hides the run's own error. `sitl_runs/` is ignored by Git. **Unit-tested only** with the fake vehicle; not yet run in PX4 SITL.

**Evidence status:** unit-tested only (`tests/test_x500_mission_telemetry.py`), with fake clocks and an in-memory fake vehicle. **One nominal SITL run passed** ([SITL record 2026-11-01](../../docs/SITL_VALIDATION_2026-11-01.md)): PX4 started the mission from the ground without a takeoff item, the monitor completed, RTL was requested and the vehicle landed. Still unobserved: the exact modes and stream rates (the run only shows they fit the current placeholders). Stall, takeover and stale-telemetry paths are unit-tested only. The 0.2 s check interval is a SITL placeholder; the return watch has its own placeholders (above).
