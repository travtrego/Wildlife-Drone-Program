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

[`mission/upload.py`](mission/upload.py) uploads those specs through MAVSDK and verifies them by reading the mission back: item count, order, position (0.10 m), altitude (0.05 m), fly-through flag and **vehicle action** must all match, or the mission is refused (`VtolReadbackError`); nothing is repaired. A spec list that is not takeoff → forward transition → plain fixed-wing waypoints → back transition → landing, an invalid home, or a MAVSDK `mission` module without the VTOL actions is refused before anything is sent. Speed is left unset so PX4's fixed-wing cruise settings apply. It never arms, starts the mission or commands a transition, and it has no entry point yet (a loopback-only VTOL SITL script is a separate step). It mirrors the X500 upload check but stays in `fighter_vtol/` until both have SITL evidence (shared-code rule).

**Evidence status:** unit tests with a fake MAVSDK mission module only (`tests/test_fighter_upload.py`). Whether MAVSDK's `download_mission` returns a VTOL mission's transitions as the same items it uploaded is unobserved; if it does not, the read-back refuses the mission (the safe outcome) and the first PX4 VTOL SITL run will show it.
