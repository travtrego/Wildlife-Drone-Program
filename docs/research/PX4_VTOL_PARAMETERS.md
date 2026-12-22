# PX4 VTOL parameters relevant to the Fighter survey planner

Research for the planned read-only PX4-limit check in `fighter_vtol/mission/px4_limits.py`.  
All figures are from the official PX4 documentation (main branch as of 2026-12-22).  
They refer to the parameter set current on docs.px4.io/main; the SITL build used for the 2026-12-21 laptop runs was PX4 `6041c961` (approx. v1.15 era). Defaults can differ slightly between versions; treat the tables as the documented main-branch defaults.

Sources accessed 2026-12-22. Anything not taken from a dated PX4 docs or source page is labelled unverified.

## Fixed-wing airspeed limits (vs planner 18 m/s cruise)

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| FW_AIRSPD_MIN | m/s | 10.0 | Minimum commanded calibrated airspeed. TECS tries harder to increase speed if below this. Must sit above stall (FW_AIRSPD_STALL) with margin. | https://docs.px4.io/main/en/advanced_config/parameter_reference | 2026-12-22 | main |
| FW_AIRSPD_MAX | m/s | 20.0 | Maximum commanded calibrated airspeed. | same | 2026-12-22 | main |
| FW_AIRSPD_TRIM | m/s | 15.0 | Trim / cruise airspeed used as the default setpoint when an airspeed controller is active. | same | 2026-12-22 | main |
| FW_AIRSPD_STALL | m/s | 7.0 | Stall airspeed used for sensor-failure detection and control-surface scaling. | same | 2026-12-22 | main |

Planner cruise of 18 m/s sits between the documented trim (15) and max (20). The checker should refuse a plan whose cruise is outside [FW_AIRSPD_MIN, FW_AIRSPD_MAX] once those parameters are read.

## Turn / loiter radius and roll limit

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| NAV_LOITER_RAD | m | 80.0 | Default fixed-wing loiter radius (Hold, Return, mission loiters). Positive = clockwise. | https://docs.px4.io/main/en/advanced_config/parameter_reference | 2026-12-22 | main |
| FW_R_LIM | deg | 50.0 | Maximum roll-angle setpoint in any altitude-controlled mode (min 35, max 75). | same | 2026-12-22 | main |
| FW_MAN_R_MAX | deg | 45.0 | Maximum manual roll angle (attitude-stabilized manual modes). | same | 2026-12-22 | main |

The planner’s 30° bank is inside both the manual and auto roll limits. Turn radius used by the planner is a model input; the checker should compare it with NAV_LOITER_RAD and with the radius implied by the cruise speed and FW_R_LIM.

## VT_* transition parameters

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| VT_TYPE | – | 0 (Tailsitter) | 0 = Tailsitter, 1 = Tiltrotor, 2 = Standard. Reboot required. Standard VTOL is the Fighter architecture. | https://docs.px4.io/main/en/advanced_config/parameter_reference | 2026-12-22 | main |
| VT_ARSP_TRANS | m/s | 10.0 | Calibrated airspeed that completes the front transition to fixed-wing. Scaled by weight ratio. | https://docs.px4.io/main/en/config_vtol/vtol_quad_configuration | 2026-12-22 | main |
| VT_ARSP_BLEND | m/s | (not listed in quick tables; typically below TRANS) | Airspeed at which multirotor attitude control begins to blend out. | same | 2026-12-22 | main |
| VT_F_TR_OL_TM | s | 6.0 | Open-loop front-transition duration when no airspeed feedback is available. | same | 2026-12-22 | main |
| VT_TRANS_TIMEOUT | s | 15.0 | Upper time limit for front transition; abort + quad-chute if exceeded. | same | 2026-12-22 | main |
| VT_FW_MIN_ALT | m | 0.0 | Quad-chute altitude: below this relative altitude in FW mode the vehicle instantly returns to MC mode and executes COM_QC_ACT. | same | 2026-12-22 | main |
| VT_B_TRANS_DUR | s | (see back-transition page) | Back-transition duration; vehicle slows to MPC_XY_CRUISE or this time, whichever first. | https://docs.px4.io/main/en/config_vtol/vtol_back_transition_tuning | 2026-12-22 | main |

## Geofence (GF_*)

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| GF_ACTION | – | 1 (Warning) or 0 (None) depending on airframe; 0 disables action | Action on emergency geofence breach: 0 None, 1 Warning, 2 Hold, 3 Return, 4 Terminate, 5 Land. | https://docs.px4.io/main/en/advanced_config/parameter_reference | 2026-12-22 | main |
| GF_MAX_HOR_DIST | m | 0 (disabled) | Horizontal radius of the cylinder geofence. 0 disables. | same | 2026-12-22 | main |
| GF_MAX_VER_DIST | m | 0 (disabled) | Vertical height of the cylinder geofence. 0 disables. | same | 2026-12-22 | main |
| GF_CONT_ACTION | – | 2 (Hold) | Action when the contingency margin is breached. More severe of this and GF_ACTION is taken if both fire. | same | 2026-12-22 | main |
| GF_CONT_H_MARGIN | m | 0 (disabled) | Horizontal distance inside the emergency fence (or a polygon) that triggers the contingency action. Not present on every board (e.g. absent on px4_fmu-v2). | https://docs.px4.io/main/en/config/safety | 2026-12-22 | main |

The 2026-12-21 SITL session set non-zero GF_* values as simulator settings. The checker already reads GF_MAX_HOR_DIST; GF_CONT_H_MARGIN remains unread (handoff 2026-12-21).

## RTL settings for VTOL

| Name | Unit | PX4 default | Meaning | Source URL | Date | PX4 version |
|---|---|---|---|---|---|---|
| RTL_RETURN_ALT | m | 60 | Minimum altitude above destination during return. Vehicle climbs to it unless already higher. | https://docs.px4.io/main/en/flight_modes_vtol/return | 2026-12-22 | main |
| RTL_DESCEND_ALT | m | 30 | Altitude above destination at which the vehicle slows/stops and (for VTOL) transitions to hover before landing. | same | 2026-12-22 | main |
| RTL_LAND_DELAY | s | 0 | Time to wait at RTL_DESCEND_ALT before landing. -1 = loiter indefinitely. | same | 2026-12-22 | main |
| RTL_LOITER_RAD | m | 80 | Loiter radius used for the descent phase if not overridden by a landing approach. | same | 2026-12-22 | main |
| RTL_TYPE | – | (vehicle-dependent; mission landing preferred for VTOL) | Return type selector. | same | 2026-12-22 | main |

VTOL return in fixed-wing mode uses RTL_RETURN_ALT; the cone (RTL_CONE_ANG) is not applied the same way as for pure multirotors. The vehicle always lands as a multicopter at the destination.

## Notes for the limit checker

- All numbers above are documented defaults, not measurements of the Fighter airframe.
- The recorded SITL build (`6041c961`) may lack GF_CONT_H_MARGIN; the checker must refuse (or explicitly accept the missing-parameter case) rather than assume the default.
- No hardware selection or vendor recommendation is made here.

Unverified: exact presence/absence of GF_CONT_H_MARGIN on the precise `6041c961` binary used for the 2026-12-21 runs (not re-checked in this research).
