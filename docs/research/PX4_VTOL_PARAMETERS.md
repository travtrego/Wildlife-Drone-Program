# PX4 VTOL parameters relevant to the Fighter survey planner

Research for Claude's planned read-only limit check (fixed-wing airspeed vs the planner's 18 m/s cruise, turn/loiter radius, roll limit, VT_* transition parameters, geofence and RTL).

All values and meanings are from the official PX4 parameter reference (auto-generated from source) at https://docs.px4.io/main/en/advanced_config/parameter_reference (main branch docs as of 2026-12-15) and the safety configuration page at https://docs.px4.io/main/en/config/safety. Defaults are the PX4 defaults shown there. Units are as documented. Anything not from those primary sources is labeled unverified. The recorded SITL sessions in this repo used PX4 revision `6041c961` (see docs/VALIDATION.md); that revision may lack some parameters present on current main (contingency geofence appears in current main docs). A future VTOL SITL must record its exact PX4 revision against these tables.

The planner's model inputs (18 m/s cruise, 30° planning bank, 250 m forward / 200 m back transition) are development placeholders, not measurements. This table does not select values or recommend settings for hardware.

## Fixed-wing airspeed limits (vs planner 18 m/s cruise)

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| FW_AIRSPD_TRIM | m/s | 15.0 | Trim (cruise) CAS. Default airspeed setpoint for the controller in level flight at default weight/load factor. Upload leaves mission speed unset, so PX4 flies this. | https://docs.px4.io/main/en/advanced_config/parameter_reference | 2026-12-11 | main |
| FW_AIRSPD_MAX | m/s | 20.0 | Maximum CAS the user can command; TECS reduces airspeed more aggressively above this. | same | same | same |
| FW_AIRSPD_MIN | m/s | 10.0 | Minimum CAS the user can command; TECS increases airspeed more aggressively below this. Must be above stall with margin; adapted for load factor. | same | same | same |
| FW_AIRSPD_STALL | m/s | 7.0 | Stall CAS; used for sensor failure detection and control-surface scaling limits. | same | same | same |

Planner 18 m/s sits between the default TRIM (15) and MAX (20). A read-only check should require the planning cruise to lie in MIN..MAX, and (because mission speed is left unset) that the turn radius computed at TRIM not exceed the plan's radius. Weight-ratio scaling applies to some airspeed parameters; document whether the check uses raw or scaled values.

## Turn / loiter radius and roll limit

Turn radius is not a single parameter. PX4 computes loiter from NAV_LOITER_RAD (or mission item radius) and limits bank via FW_R_LIM. Approximate coordinated-turn radius R = V² / (g tan φ) is a planning approximation only (unverified against PX4's NPFG implementation). L1 controller (FW_L1_PERIOD) has been removed; current guidance uses NPFG_PERIOD (seconds; default 10.0 confirmed on main and v1.16 parameter reference).

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| NAV_LOITER_RAD | m | 80.0 | Default fixed-wing loiter radius (Hold, Return, etc.). Sign sets direction (positive clockwise). A loiter circle centred on the farthest fixed-wing point must stay inside GF_MAX_HOR_DIST. | https://docs.px4.io/main/en/advanced_config/parameter_reference | 2026-12-11 | main |
| FW_R_LIM | deg | 50.0 | Maximum roll angle setpoint in any altitude-controlled mode. | same | same | same |
| FW_R_RMAX | deg/s | 70.0 | Maximum roll rate setpoint. | same | same | same |
| NPFG_PERIOD | s | 10.0 | Period of NPFG control law (current guidance; L1 removed). | same | same | same |

At 18 m/s and 30° bank the approximate radius is ~57 m (g=9.81, tan 30°≈0.577). Default PX4 loiter is 80 m; default roll limit is 50°. A check should refuse planned bank > FW_R_LIM. Planned turn radius vs NAV_LOITER_RAD is not a direct contradiction; the real constraint is the loiter circle fitting inside the geofence.

## VTOL transition parameters (VT_*)

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| VT_ARSP_TRANS | m/s | 10.0 | CAS at which front transition can complete (scaled by weight ratio). | https://docs.px4.io/main/en/advanced_config/parameter_reference | 2026-12-11 | main |
| VT_ARSP_BLEND | m/s | 8.0 | CAS where blending of MC control begins in front transition. | same | same | same |
| VT_TRANS_MIN_TM | s | 2.0 | Minimum time for front transition. | same | same | same |
| VT_F_TR_OL_TM | s | 6.0 | Open-loop front-transition time when no airspeed feedback. | same | same | same |
| VT_TRANS_TIMEOUT | s | 15.0 | Front-transition timeout; abort and Quadchute after this. | same | same | same |
| VT_B_DEC_MSS | m/s² | 2.0 | Approximate deceleration during back-transition (used for distance calculation). | same | same | same |
| VT_FWD_THRUST_EN | — | 0 | Enable fixed-wing actuation in hover for forward acceleration (0=disabled). | same | same | same |
| VT_TYPE | — | 0 | VTOL type (0=Tailsitter, 1=Tiltrotor, 2=Standard). | same | same | same |

Planner placeholders: 250 m forward / 200 m back. These are distances, not times; PX4 uses airspeed and the above times/deceleration. A check should ensure planned transition distances are consistent with the enabled PX4 airspeed and time parameters (unverified numerically until a SITL run).

## Geofence (GF_*)

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| GF_MAX_HOR_DIST | m | 0.0 | Max horizontal distance from Home; triggers GF_ACTION beyond this. Disabled if 0. | https://docs.px4.io/main/en/advanced_config/parameter_reference | 2026-12-11 | main |
| GF_MAX_VER_DIST | m | 0.0 | Max vertical distance from Home; disabled if 0. | same | same | same |
| GF_ACTION | — | 2 | Action on breach: 0=none, 1=warn, 2=Hold/Loiter, 3=RTL, 4=Terminate, 5=Land. | same | same | same |
| GF_CONT_H_MARGIN | m | 0.0 | Contingency horizontal margin before GF_MAX_HOR_DIST (triggers GF_CONT_ACTION). Disabled if 0. Available only on boards that check mission path against geofence (not e.g. px4_fmu-v2). | https://docs.px4.io/main/en/advanced_config/parameter_reference and https://docs.px4.io/main/en/config/safety | 2026-12-15 | main |
| GF_CONT_ACTION | — | 2 | Contingency geofence breach action (milder than emergency): 0=None, 1=Warning, 2=Hold mode, 3=Return mode, 5=Land mode. If emergency also breached, the more severe of this and GF_ACTION is taken. | same | same | same |

Same pattern as the X500 check: refuse if companion advisory limits are looser than an enabled PX4 fence, or if the fence is disabled (0). When GF_CONT_H_MARGIN > 0, PX4 rejects missions that come too close to the emergency fence (safety page). The current read-only check in fighter_vtol/mission/px4_limits.py does not read GF_CONT_H_MARGIN, so it may accept a plan that PX4 would reject on upload.

## RTL settings for VTOL

VTOL follows fixed-wing RTL behaviour while in FW mode and multicopter while in MC mode; always transitions back to MC before landing.

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| RTL_RETURN_ALT | m | 60.0 | Minimum altitude above destination during return (climbs to it unless already higher). Adjusted by cone. | https://docs.px4.io/main/en/advanced_config/parameter_reference and https://docs.px4.io/main/en/flight_modes_vtol/return | 2026-12-11 | main |
| RTL_DESCEND_ALT | m | 30.0 | Altitude at which initial descent slows/stops before landing. | same | same | same |
| RTL_CONE_ANG | deg | 45 | Half-angle of the return-altitude cone (0=always RTL_RETURN_ALT, 90≈current altitude or descend). | same | same | same |
| RTL_LAND_DELAY | s | 0 | Time to wait at descend altitude before landing (-1 = loiter indefinitely). | same | same | same |
| RTL_TYPE | — | 0 | Return type: 0=Direct to home or rally point; other values change path (mission landing, reverse mission, etc.). | same | same | same |

Same concern as X500: a high RTL_RETURN_ALT must stay inside an enabled vertical geofence, or the return will breach it. Cone reduction near home is not modelled in a simple check (worst case). RTL_TYPE can change the return path more than the cone.

## Notes for a read-only limit check

- All parameters are read-only from the companion; never set them.
- Defaults of 0 for geofence means disabled (refuse, matching X500 decision).
- Airspeed and transition parameters are scaled by weight ratio in some cases; the check should document whether it uses the raw parameter or a scaled value.
- Turn radius is derived; refuse planned bank > FW_R_LIM. For loiter, ensure a circle of radius NAV_LOITER_RAD (or the planned radius) centred on the farthest point stays inside GF_MAX_HOR_DIST.
- Sources are the live main docs; a specific SITL PX4 revision may differ. Record the revision in any future SITL validation.
- Unverified: exact numerical match between planner's spherical projection and PX4 MapProjection, and how MAVSDK vehicle_action maps to PX4 VTOL mission items (needs the first VTOL SITL upload/download observation).

This research is observations from published docs only. No SITL was run in this session (PX4/Gazebo not available in the environment). Updated 2026-12-15 in response to Claude's re-review on PR #46: added GF_CONT_ACTION row and safety-page citation with mission-rejection note, confirmed NPFG_PERIOD default 10 s on main/v1.16, noted contingency availability limits and SITL revision 6041c961, restored handoff quotes.
