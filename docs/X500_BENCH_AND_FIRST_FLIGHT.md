# X500 bench and first-flight preparation

**Status: plan only. Nothing on this page has been done.** No X500 bench, parameter or flight record exists in this repository yet ([issue #1](https://github.com/travtrego/Wildlife-Drone-Program/issues/1)). Battery: a Tattu 4S 5200 mAh 35C LiPo (XT60) and a RadioMaster RP3 V2 ExpressLRS 2.4 GHz receiver are purchased; the RC transmitter and charger are still to buy (owner, 2026-12-23). This corrects the 2026-11-12 note that 4S 5500 mAh packs were already bought. This page lists what to check and what to write down. It contains **no X500 values**: every blank is filled from the assembled aircraft, an owner choice or a log, with a reference.

Three parts, in order:

1. [Props-off bench checklist](#1-props-off-bench-checklist): motor order and direction, RC and data-link failsafes, geofence, battery failsafe and RTL, checked with the propellers removed.
2. [PX4 parameter worksheet](#2-px4-parameter-worksheet): the PX4 parameters the companion flight layer reads or relies on, and how each one must relate to the companion profile.
3. [First-flight card](#3-first-flight-card-what-fills-the-real-x500-profile): which flight or bench observation fills each of the 15 fields of the real-X500 profile ([`x500_real_profile.py`](../x500/flight/x500_real_profile.py)).

Boundaries:

- PX4 keeps stabilization, failsafes, geofence, RTL and pilot override. Nothing here disables an arming check, safety check or failsafe to get a pass. If PX4 refuses to arm, record its message and fix the cause.
- No companion script connects to the real X500. All SITL entry points refuse non-loopback endpoints, and a real-aircraft connection path is an owner decision that is not implemented. Bench and first flights here use QGroundControl and the RC transmitter only.
- **Parameter names** below were checked against the PX4 documentation on 2026-12-07 ([safety/failsafe configuration](https://docs.px4.io/main/en/config/safety), [multicopter Return mode](https://docs.px4.io/main/en/flight_modes_mc/return)) unless marked *(not checked)*. None was checked against the firmware that will run on the X500's Pixhawk. Record the PX4 version first; if a name or option list differs in that version, the firmware wins and this page gets fixed.
- **Option numbers** (for example `GF_ACTION` 3 = Return) are not repeated here except where the code depends on them. Choose by name in QGroundControl, then record the number QGC stores.

## 0. Record once, before anything else

| Item | Value | How |
|---|---|---|
| Date, place, people present | | |
| Repository commit used for this page | | `git log -1 --oneline` |
| PX4 firmware version and git hash on the Pixhawk | | QGC → Analyze Tools → MAVLink Console: `ver all` *(command not checked on this firmware)*; or the QGC firmware summary |
| QGroundControl version | | QGC → Application Settings |
| Airframe selected in PX4 (name and `SYS_AUTOSTART` *(not checked)*) | | QGC → Vehicle Setup → Airframe |
| Flight controller, power module, GNSS, telemetry radio, RC receiver: exact model and serial where printed | | Label or packaging; photograph |
| Assembled mass without battery; battery mass (each pack, labelled) | | Scale; record the scale used |
| Full parameter export (file name and SHA-256) | | QGC → Parameters → Tools → Save to file. Keep the file outside Git; record name and checksum here |

## 1. Props-off bench checklist

**Propellers stay off for this whole section.** Motors still spin when armed; keep hands, cables and loose items clear, and restrain the frame. Charge and balance the pack with the charger once it arrives; record resting per-cell voltage before connecting it.

| # | Check | How (props off) | Expected | Record |
|---|---|---|---|---|
| B1 | Props removed | Look at all four motors | No propellers fitted | Photo |
| B2 | Pack state | Charger or cell checker | All cells within the charger's balance tolerance, pack undamaged | Per-cell voltages, pack label |
| B3 | Firmware and airframe | Section 0 | PX4 boots; airframe set to the Holybro X500 V2 entry | Section 0 rows |
| B4 | Sensor calibration | QGC → Sensors: accelerometer, gyro, compass, level horizon | QGC reports each calibration complete; no persistent preflight errors in the QGC message log | Any warnings, verbatim |
| B5 | Motor order | QGC → Actuators → motor test, one motor at a time, lowest test setting | The motor that spins matches the position in the PX4 airframe diagram for that frame | Motor number → physical position, for all four |
| B6 | Motor direction | Same test; a strip of tape on the bell shows rotation | Each motor turns in the direction the PX4 airframe diagram shows. A wrong direction is fixed by the ESC/actuator setting or motor wires, then re-tested | Direction per motor; what was changed |
| B7 | RC calibration and switches | QGC → Radio, then Flight Modes | Stick directions correct; a mode switch reaches a manual mode, Position, Return; a kill switch is assigned | Channel map, switch → mode table |
| B8 | Kill switch | Arm (props off), flip kill switch | Motors stop immediately | Observed / not observed |
| B9 | RC loss failsafe | Arm (props off), switch the transmitter off | After `COM_RC_LOSS_T` plus `COM_FAIL_ACT_T`, QGC shows the RC-loss failsafe and the action set in `NAV_RCL_ACT`. On the ground PX4 may disarm instead; record what it does | QGC messages, time to reaction, ULog name |
| B10 | Data-link loss failsafe | Arm (props off), unplug the ground telemetry radio (RC on) | After `COM_DL_LOSS_T` plus `COM_FAIL_ACT_T`, the reaction set in `NAV_DLL_ACT`. QGC cannot show it while unplugged: reconnect, then check the QGC message log and the ULog | Reaction, time, ULog name |
| B11 | Geofence | Parameters screen | `GF_MAX_HOR_DIST` and `GF_MAX_VER_DIST` non-zero (0 disables them), `GF_ACTION` Hold, Return or Land | Values (worksheet) |
| B12 | Battery failsafe | Parameters screen; voltage shown in QGC vs a meter at the pack | Thresholds and `COM_LOW_BAT_ACT` as chosen; QGC voltage agrees with the meter within the power module's calibration | Both voltages; whether the power module was calibrated |
| B13 | Return (RTL) | Parameters screen | `RTL_RETURN_ALT` at or below `GF_MAX_VER_DIST`; `RTL_LAND_DELAY` not -1 (see worksheet) | Values |
| B14 | Disarm after landing | Parameters screen | `COM_DISARM_LAND` set (not disabled) | Value |
| B15 | Log | After B8–B10 | A ULog exists for the bench session | ULog name and SHA-256 (file stays outside Git) |
| B16 | Parameter export after changes | Section 0 export again | — | File name and SHA-256 |

Not done on the bench: anything with propellers fitted, hover, battery failsafe under load, GNSS quality outdoors, link range. Those belong to the first flights below.

## 2. PX4 parameter worksheet

Two groups. **Read by the code** are the parameters [`px4_limits.py`](../x500/flight/px4_limits.py) reads before upload in SITL; it refuses the mission when a condition in the third column fails. **Relied on, not read** are parameters whose setting the companion design assumes but which no code reads today. On the real X500 nothing reads either group yet (no real-aircraft entry point), so this worksheet is the check until one exists.

### Read by the code (`px4_limits.py`)

| Parameter | What the flight layer does with it | Required relation (from the code) | X500 value | Source / reference |
|---|---|---|---|---|
| `GF_MAX_HOR_DIST` | Geofence radius, m | Non-zero; ≥ profile `max_distance_from_home_m` | | |
| `GF_MAX_VER_DIST` | Geofence height, m | Non-zero; ≥ profile `max_relative_altitude_m`; ≥ `RTL_RETURN_ALT` | | |
| `GF_ACTION` | Breach action | Hold (2), Return (3) or Land (5) only (owner decision 2026-11-06). Terminate refuses; not decided for the real aircraft | | |
| `MPC_XY_VEL_MAX` | Max horizontal speed, m/s | ≥ profile `max_speed_m_s` | | |
| `BAT_LOW_THR` | Low-battery threshold, fraction 0–1 | ≤ profile `min_battery_fraction` | | |
| `RTL_RETURN_ALT` | Return altitude, m (PX4 default 60) | ≤ `GF_MAX_VER_DIST` (owner decision 2026-11-12; not limited to the companion ceiling). `RTL_CONE_ANG` is not modelled, so the check is worst case | | |

### Relied on, not read

| Parameter | Why the companion design depends on it | What to check | X500 value | Source / reference |
|---|---|---|---|---|
| `NAV_DLL_ACT`, `COM_DL_LOSS_T` | The mission monitor and return watch end `TELEMETRY_STALE` and send **nothing**. PX4's data-link-loss failsafe acts only when PX4 loses its **last ground station**; if the companion's telemetry goes stale while QGC still sees PX4, no PX4 failsafe is expected and the aircraft keeps flying the mission with no companion watching, so the pilot or QGC must act (audit 2026-12-21; SITL rows A7a/A7b in the [run sheet](X500_SITL_PART_A_RUN_SHEET.md)) | `NAV_DLL_ACT` not Disabled; action chosen by the owner | | |
| `NAV_RCL_ACT`, `COM_RC_LOSS_T` | Pilot authority; the companion yields to pilot modes | Action chosen by the owner; bench B9 observed | | |
| `COM_FAIL_ACT_T` | Delay before a failsafe action (pilot can override during it) | Value recorded; adds to observed failsafe times | | |
| `COM_LOW_BAT_ACT`, `BAT_CRIT_THR`, `BAT_EMERGEN_THR` *(threshold names not checked)* | The companion battery minimum is a launch gate only; PX4 handles battery in flight | Action chosen by the owner; thresholds ordered low > critical > emergency | | |
| `RTL_DESCEND_ALT`, `RTL_LAND_DELAY` | Every companion mission ends with an RTL request; the return watch passes only on landed **and** disarmed within `max_return_time_s` | `RTL_LAND_DELAY` is not -1 (−1 loiters instead of landing, so the watch would time out); any delay is inside `max_return_time_s` | | |
| `RTL_CONE_ANG`, `RTL_TYPE`, `RTL_MIN_DIST` | Change where and how high PX4 returns | Recorded; the companion assumes a return to home (multicopter default type 0, per PX4 docs) | | |
| `COM_DISARM_LAND` | Return watch `disarm_timeout_s` must exceed PX4's auto-disarm delay | Not disabled; `disarm_timeout_s` > this value | | |
| `COM_DISARM_PRFLT` | PX4 disarms if takeoff does not follow arming in time; the monitor's `start_timeout_s` must fit inside it | Recorded; compare with `start_timeout_s` | | |
| `COM_ARM_BAT_MIN` | PX4's own arming battery minimum (default uses the critical level) | Recorded; the companion minimum (`min_battery_fraction`) is the stricter gate | | |

## 3. First-flight card: what fills the real-X500 profile

The profile ([`aircraft_profile.py`](../x500/flight/aircraft_profile.py)) refuses until each of 15 fields has a value, a source of an accepted kind and a reference. This table says which observation supplies each. Fields marked *owner choice* are decisions, informed by the flights; the others are read from logs. Every time value is observed and then given a margin the owner chooses; the margin and the reasoning go in the reference.

Flights here are flown by the pilot with QGroundControl (manual/reference flights, then a QGC-uploaded waypoint mission), matching issue #1's exit criterion. The companion scripts are not used on the real aircraft. Log values come from the ULog; topic and field names below *(not checked)* come from PX4's uORB message documentation and should be confirmed in the first log (`vehicle_status`: `nav_state`, `arming_state`; `vehicle_land_detected`: `landed`; `mission_result`: `seq_current`, `seq_reached`, `finished`; `battery_status`: `remaining`).

| Profile field | Accepted source | Observation that fills it | Flight / run |
|---|---|---|---|
| `max_relative_altitude_m` | owner choice | Chosen ceiling for test missions; must be ≤ `GF_MAX_VER_DIST` | Before F3 |
| `min_waypoint_altitude_m` | owner choice | Obstacle clearance at the test field | Before F3 |
| `max_distance_from_home_m` | owner choice | Visual-line-of-sight distance at the field; ≤ `GF_MAX_HOR_DIST` | Before F3 |
| `max_speed_m_s` | owner choice | Speed the pilot is comfortable recovering from (F2); ≤ `MPC_XY_VEL_MAX` | After F2 |
| `max_waypoints` | owner choice | — | Before F3 |
| `min_battery_fraction` | owner choice | ≥ `BAT_LOW_THR`; informed by F1/F2 battery use. SITL's 40 % (owner, 2026-10-31) does not carry over automatically | After F2 |
| `max_telemetry_age_s` | owner, bench or flight | Largest gap in mode/armed/in-air reception over the real telemetry link. **No tool records this yet**: it needs a read-only companion link to the real aircraft, which is an owner decision. Until then: owner choice | Open |
| `start_timeout_s` | owner or flight | ULog: mission start command → `nav_state` = mission with `arming_state` armed | F3 |
| `max_item_time_s` | owner or flight | ULog: longest interval between `mission_result.seq_current` changes, including the takeoff climb | F3 (each mission flown) |
| `max_mission_time_s` | owner or flight | ULog: mission start → `mission_result.finished` | F3 |
| `completion_grace_s` | owner or flight | ULog: switch to Hold/loiter after the last item → `seq_reached` of the final item (SITL showed Hold first on 2026-11-01) | F3 |
| `accept_timeout_s` | owner or flight | ULog: Return command (QGC) → `nav_state` = Return | F3 end |
| `max_return_time_s` | owner or flight | ULog: Return command from the farthest planned point → landed and disarmed (includes `RTL_LAND_DELAY`) | F3 end |
| `disarm_timeout_s` | owner or flight | ULog: `landed` → disarmed; compare with `COM_DISARM_LAND` | F1–F3 |
| `usable_flight_time_s` | **flight measurement only** | ULog: takeoff → `battery_status.remaining` reaching the owner's landing reserve, same pack type and configuration. Never the catalogue hover claim; never nominal pack energy | F4 |

Suggested flight sequence (each its own log, each recorded before the next; any surprise stops the sequence):

| Flight | What | Fills / confirms |
|---|---|---|
| F1 | Short hover in a stabilized/altitude mode near the ground, land, disarm | Props-on behaviour, vibration and battery-voltage sanity, `disarm_timeout_s` observation |
| F2 | Manual/reference flight in Position mode inside the geofence; pilot-commanded Return once | Handling for `max_speed_m_s`, Return behaviour, battery use for `min_battery_fraction` |
| F3 | A short waypoint mission uploaded from QGC, ended with Return | Mission and return timings |
| F4 | Endurance characterisation to the owner's landing reserve (not to a failsafe) | `usable_flight_time_s` |

In-flight failsafe tests (RC loss, data-link loss, battery) follow the PX4 failsafe test card ([MC_04](https://docs.px4.io/main/en/test_cards/mc_04_failsafe_testing)) only after F2 and only if the owner decides to run them; the bench checks in section 1 do not replace them.

## Record each session

Use a new dated file, `docs/X500_BENCH_<date>.md` or `docs/X500_FLIGHT_<date>.md`, with section 0, the filled rows, QGC messages verbatim, ULog names and SHA-256 (logs stay outside Git), what went wrong and what was not done. Then update [VALIDATION.md](VALIDATION.md) and [STATUS.md](STATUS.md). Filling a profile field in `x500_real_profile.py` is a separate, reviewed change that cites that record.
