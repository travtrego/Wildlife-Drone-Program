# Fighter 2430 VTOL

## Role
Dedicated long-endurance mapping and surveillance aircraft. It is not the close-range Coyote platform.

## Current engineering baseline
- MFE Fighter 2430 KIT
- 4+1 lift-and-cruise layout
- 12S architecture
- lift candidate: 4x V505 KV260
- preferred lift prop: 16x5.4, primarily for thermal/current margin
- 60A 12S-capable FOC ESC class
- cruise candidate: AT4130 KV230
- folding FS15x8-class cruise prop
- AT115A-class cruise ESC
- battery target: 12S 20-22 Ah, pending measured mass and CG
- Pixhawk 6X Pro class autopilot
- Jetson Orin NX 16 GB class companion computer
- external 12S-compatible UBEC for Jetson/baseboard
- dual-antenna RTK GNSS + airspeed sensor

## Payload philosophy
Use mission-specific swappable payloads rather than carrying every sensor simultaneously.

Candidate modules:
- Sony ILX-LR1 high-resolution RGB mapping
- MicaSense Altum-PT multispectral / thermal science mapping
- stabilized EO/IR surveillance module
- lightweight mapping LiDAR only if a mission requires canopy/bare-earth/3D structure work

## Stage 1 on airframe arrival
Before freezing propulsion:
1. identify exact airframe revision
2. assemble bare airframe
3. weigh it
4. measure motor mounts
5. measure prop clearance
6. confirm payload bay dimensions
7. record empty CG and manufacturer CG range
8. reconcile actual mass with conservative MTOW/payload assumptions

The delivered hardware and measured aircraft take precedence over conflicting reseller specifications.

## Software — unit-test stage only

[`mission/survey_plan.py`](mission/survey_plan.py) turns a rectangular survey area into a deterministic, ordered list of *proposed* mission items: VTOL takeoff at home, transition to fixed-wing, survey lines with one-turn-radius lead-in/run-out, an inbound approach, back-transition and VTOL landing at home. It sends nothing; PX4 keeps transitions, fixed-wing guidance, geofence, failsafes, RTL and pilot override.

The planner rejects a plan instead of tightening it when:
- a 180-degree turn between consecutive lines would be narrower than twice the modeled turn radius (tight spacing is first handled by interleaving lines 0, g, 2g, …, then 1, 1+g, …);
- the first line is too close to home for the modeled forward transition plus alignment;
- any fixed-wing point, padded by one turn radius, leaves the advisory distance from home;
- altitudes leave the advisory band (survey and transition at or above the fixed-wing floor, at most 120 m).

**Evidence status:** unit tests only (`tests/test_fighter_survey_plan.py`). Not wired to MAVSDK, not run in PX4 VTOL SITL, not bench- or flight-tested. `FighterModelInputs` (18 m/s cruise, 30° planning bank, 250 m forward / 200 m back transition) and `SurveyLimits` are **model inputs / development placeholders**, not measurements of this airframe or its PX4 parameters. Wind, climb, terrain, obstacles and energy are not modeled.

[`mission/mission_items.py`](mission/mission_items.py) converts a checked plan into global *mission-item specs* (latitude/longitude, altitude above home, fly-through flag and an action named after MAVSDK `MissionItem.VehicleAction`: TAKEOFF, TRANSITION_TO_FW, NONE, TRANSITION_TO_MC, LAND). It uses a spherical azimuthal-equidistant projection in the form PX4's `MapProjection` uses (not compared numerically with a PX4 build), and refuses plans whose phase order is not takeoff → forward transition → fixed-wing waypoints → back transition → landing at home, plus non-finite, far (>10 km), above-120 m or at/below-home intermediate points. It imports no MAVSDK, uploads nothing and opens no vehicle connection.

**Evidence status:** unit tests only (`tests/test_fighter_mission_items.py`). How PX4 executes these actions on a VTOL (for example whether MAVSDK TAKEOFF becomes a VTOL takeoff) is unverified until a PX4 standard-VTOL SITL run.

[`mission/upload.py`](mission/upload.py) uploads those specs through MAVSDK and verifies them by reading the mission back: item count, order, position (0.10 m), altitude (0.05 m), fly-through flag and **vehicle action** must all match, or the mission is refused (`VtolReadbackError`); nothing is repaired. A spec list that is not takeoff → forward transition → plain fixed-wing waypoints → back transition → landing, an invalid home, or a MAVSDK `mission` module without the VTOL actions is refused before anything is sent. Speed is left unset so PX4's fixed-wing cruise settings apply. It never arms, starts the mission or commands a transition. Its entry point is the loopback-only [`simulation/mavsdk/vtol_upload_check.py`](../simulation/mavsdk/vtol_upload_check.py) (plan → disarmed/on-ground gate → read-only PX4-limit check → upload/read-back; unit-tested with fakes only, not yet run in SITL; [checklist Part C](../simulation/mavsdk/SITL_SESSION_CHECKLIST.md)). It mirrors the X500 upload check but stays in `fighter_vtol/` until both have SITL evidence (shared-code rule).

**Evidence status:** unit tests with a fake MAVSDK mission module only (`tests/test_fighter_upload.py`). Whether MAVSDK's `download_mission` returns a VTOL mission's transitions as the same items it uploaded is unobserved; if it does not, the read-back refuses the mission (the safe outcome) and the first PX4 VTOL SITL run will show it.

**Raw upload (2026-12-21).** The first PX4 VTOL SITL attempt ([record](../docs/SITL_VALIDATION_2026-12-21_LAPTOP.md)) was rejected with `INVALID_ARGUMENT`. Source review found the cause: MAVSDK 3.17.2's `Mission` plugin puts latitude, longitude and altitude on `DO_VTOL_TRANSITION`, which PX4 `6041c961` accepts with param1/param2 only. [`mission/raw_items.py`](mission/raw_items.py) therefore encodes the specs as raw `MISSION_ITEM_INT` items for MAVSDK `MissionRaw`. Transitions carry only the target state; everything else matches what MAVSDK sent. `upload_and_verify_vtol_raw` reads them back and compares command, frame, position, altitude, hold time and transition state. The SITL entry point now uses this path. It is unit-tested, including a transcription of PX4's param table for the four commands used. On 2026-12-21 it passed one laptop `gz_standard_vtol` upload/read-back (31 items, both transitions, no PX4 mission or feasibility warning; [record](../docs/SITL_VALIDATION_2026-12-21_LAPTOP.md), addendum). Nothing was armed or flown.

[`mission/px4_limits.py`](mission/px4_limits.py) is a read-only, pure check that a checked survey plan does not contradict the PX4 settings that govern it. The caller passes parameter values already read from the vehicle; the module reads nothing and sets nothing. It refuses (never adjusts) when: `VT_TYPE` is not standard VTOL (2); PX4 airspeeds are inconsistent or the planning airspeed lies outside `FW_AIRSPD_MIN..MAX`; `FW_AIRSPD_TRIM` is faster than the planning airspeed (upload leaves mission speed unset, so PX4 flies trim and every planned turn would be too tight); the planning bank exceeds `FW_R_LIM`; the horizontal or vertical geofence is disabled (0) or tighter than the companion limits, or the farthest fixed-wing point plus the turn radius or `|NAV_LOITER_RAD|` leaves `GF_MAX_HOR_DIST`; `GF_ACTION` is not Hold, Return or Land; `RTL_RETURN_ALT` is above the vertical fence or below the planner's fixed-wing floor; or the planned back-transition distance is shorter than the still-air stop from trim at `VT_B_DEC_MSS`. Forward-transition distance, `VT_ARSP_TRANS`, transition timeouts, wind, terrain, energy and weight-ratio airspeed scaling are not checked.

**Evidence status:** unit tests with hand-written parameter values only (`tests/test_fighter_px4_limits.py`). Parameter names, units and enum meanings are from PX4 documentation and were not checked against a PX4 build or read from a VTOL SITL vehicle; a missing or renamed parameter refuses. Passing means the plan does not contradict these settings, not that the settings suit the Fighter airframe.

[`mission/vtol_monitor.py`](mission/vtol_monitor.py) classifies a running survey from telemetry samples the caller passes in (flight mode, armed, in air, MAVSDK VTOL state, raw mission progress). `VtolMissionLayout.from_raw_items` finds the forward and back `DO_VTOL_TRANSITION` items and the final `NAV_LAND` in the uploaded raw mission; the monitor then reports the phase (hover takeoff → forward transition → fixed-wing → back transition → hover landing → landed) and ends the attempt when something does not fit. It never commands anything and imports no MAVSDK.
- A pilot mode or PX4 RTL/LAND ends it with **no** recommendation, ahead of every deadline and even when other fields of that sample are malformed.
- A VTOL state that does not fit the item sequence (fixed-wing before the forward-transition item, hover again before the back-transition item, fixed-wing after it, any phase going backwards) ends `unexpected_vtol_state` with no recommendation. One item of telemetry lag is tolerated at each transition.
- A transition that runs past the companion budget ends `transition_stalled` with no recommendation: PX4's own `VT_TRANS_TIMEOUT` and quad-chute own that case.
- Only an item stall or the mission time budget running out in steady hover or fixed-wing flight, still in MISSION mode, ends with a *proposed* RTL. The caller decides whether to send it; PX4 decides how to fly it. No RTL is proposed while PX4 reports a transition, including when a budget expires on the first sample that reports one.
- Landing at the last item with PX4 still in MISSION (or HOLD), after an observed airborne state, completes the attempt, armed or disarmed.
- Time budgets end an attempt only on a sample taken after the budget ran out, never on `check()` alone, so the result does not depend on whether `check()` or `update()` runs first. If that sample itself shows why the attempt ended (another mode, a VTOL state that does not fit, a disarm, an early landing, a changed mission), that ending is reported with no recommendation. A late sample never completes or advances an attempt whose budget has run out. `check()` applies only the telemetry-age rule and the start timeout.

**Evidence status:** unit tests with hand-written samples only (`tests/test_fighter_vtol_monitor.py`). No SITL entry point uses it yet. MAVSDK's VTOL-state names, whether PX4 keeps the transition item current for the whole transition, and whether progress reaches the total after landing are **unobserved** for a VTOL. `fighter_sitl_monitor_settings()` values (15 s start, 240 s per item, 30 s per transition, 1800 s mission, 2 s telemetry age) are **SITL development placeholders**, not Fighter measurements or PX4 parameters; the mission budget is not an energy budget.
