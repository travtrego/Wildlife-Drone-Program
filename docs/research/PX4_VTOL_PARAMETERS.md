# PX4 VTOL parameters relevant to the Fighter survey planner

Research for the read-only VTOL PX4-limit check in [`fighter_vtol/mission/px4_limits.py`](../../fighter_vtol/mission/px4_limits.py) and its planned extensions. Re-verified 2026-12-23 and again 2026-12-29 (see [Provenance](#provenance)). It contains no Fighter measurements and no recommended settings for any aircraft.

## How to read the tables

Each parameter has up to four different values. They are kept apart on purpose:

| Column | What it is | Source |
|---|---|---|
| **Reference default (main)** | Default in PX4's official parameter reference on the `main` branch | `docs/en/advanced_config/parameter_reference.md` (the source of [docs.px4.io parameter reference](https://docs.px4.io/main/en/advanced_config/parameter_reference)) and the parameter definition files, at PX4 main `241baa5`, 2026-12-23 |
| **Default at `6041c961`** | Default compiled into the recorded SITL build | Parameter definition files at PX4 `6041c961dd619b08f9a726a4052b1fadf1f98e94` (2026-09-03), the build used for every recorded SITL run in this repo |
| **`gz_standard_vtol` override** | `param set-default` in that build's simulated airframe (`4004_gz_standard_vtol`, which sources `rc.vtol_defaults`) | `ROMFS/px4fmu_common/init.d-posix/airframes/4004_gz_standard_vtol` and `ROMFS/px4fmu_common/init.d/rc.vtol_defaults` at `6041c961`; "—" means no override |
| **Readback 2026-12-21** | Value PX4 actually reported to `vtol_upload_check` in the laptop C2 re-run | [December 21 record](../SITL_VALIDATION_2026-12-21_LAPTOP.md), addendum (one session, fresh `gz_standard_vtol`). Values marked † were set by that session in the PX4 shell, so they are not defaults. "not read" means the script did not read it; nothing is inferred |

Only the readback column is an observation. The other three are what the code and docs say, which a real Fighter's firmware and airframe setup can change. Planner numbers (18 m/s cruise, 30° planning bank, 250 m forward / 200 m back transition) are development placeholders until issue #2.

## Fixed-wing airspeed limits (vs planner 18 m/s cruise)

| Name | Unit | Reference default (main) | Default at `6041c961` | `gz_standard_vtol` override | Readback 2026-12-21 | Meaning |
|---|---|---|---|---|---|---|
| FW_AIRSPD_MIN | m/s | 10.0 | 10.0 | — | 10.0 | Minimum calibrated airspeed the user can command |
| FW_AIRSPD_TRIM | m/s | 15.0 | 15.0 | — | 15.0 | Trim (cruise) airspeed. Mission speed is left unset by the upload, so PX4 flies this |
| FW_AIRSPD_MAX | m/s | 20.0 | 20.0 | — | 20.0 | Maximum calibrated airspeed the user can command |
| FW_AIRSPD_STALL | m/s | 7.0 | 7.0 | — | not read | Stall airspeed (sensor-failure detection, control-surface scaling) |

The checker already reads MIN, TRIM and MAX (#47) and refuses a planning cruise outside MIN..MAX, or a TRIM faster than the planning cruise, which would make every planned turn too tight. Some airspeed limits scale with the weight ratio; the checker compares raw values.

## Turn / loiter radius and roll limit

| Name | Unit | Reference default (main) | Default at `6041c961` | `gz_standard_vtol` override | Readback 2026-12-21 | Meaning |
|---|---|---|---|---|---|---|
| NAV_LOITER_RAD | m | 80.0 | 80.0 | — | 80.0 | Default fixed-wing loiter radius (Hold, Return, mission loiters); sign sets direction |
| FW_R_LIM | deg | 50.0 | 50.0 | — | 50.0 | Maximum roll-angle setpoint in altitude-controlled modes |
| FW_R_RMAX | deg/s | 70.0 | 70.0 | — | not read | Maximum roll-rate setpoint |
| FW_MAN_R_MAX | deg | 45.0 | 45.0 | — | not read | Maximum roll in attitude-stabilized manual modes |
| NPFG_PERIOD | s | 10.0 | 10.0 | **12** | not read | Period of the NPFG path-following law (the L1 controller and `FW_L1_PERIOD` no longer exist at either revision) |

Turn radius is not a PX4 parameter. The planner's R = V² / (g·tan φ) (about 57 m at 18 m/s and 30°) is a planning approximation, not checked against NPFG. The checker refuses a planning bank above FW_R_LIM, and requires the farthest fixed-wing point plus the larger of the turn radius and |NAV_LOITER_RAD| to stay inside GF_MAX_HOR_DIST.

## VTOL transition parameters (VT_*)

| Name | Unit | Reference default (main) | Default at `6041c961` | `gz_standard_vtol` override | Readback 2026-12-21 | Meaning |
|---|---|---|---|---|---|---|
| VT_TYPE | — | 0 (Tailsitter) | 0 | **2** (Standard) | 2 | VTOL type: 0 Tailsitter, 1 Tiltrotor, 2 Standard. Reboot required. The checker refuses anything but 2 |
| VT_ARSP_TRANS | m/s | 10.0 | 10.0 | — | not read | Airspeed that completes the front transition (scaled by √weight ratio) |
| VT_ARSP_BLEND | m/s | 8.0 | 8.0 | — | not read | Airspeed at which MC control starts blending down in the front transition |
| VT_TRANS_MIN_TM | s | 2.0 | 2.0 | — | not read | Minimum front-transition time |
| VT_F_TR_OL_TM | s | 6.0 | 6.0 | — | not read | Open-loop front-transition time without airspeed feedback |
| VT_TRANS_TIMEOUT | s | 15.0 | 15.0 | — | not read | Front-transition timeout; abort and quad-chute after this |
| VT_B_TRANS_DUR | s | 10.0 | 10.0 | — | not read | Maximum back-transition duration (also ends below MPC_XY_CRUISE groundspeed) |
| VT_B_DEC_MSS | m/s² | 2.0 | 2.0 | — | 2.0 | Approximate back-transition deceleration; the checker uses it for the still-air stopping distance from trim |
| VT_FW_MIN_ALT | m | 0.0 | 0.0 | — | not read | Quad-chute altitude: below this relative altitude in FW mode the vehicle switches to MC and runs COM_QC_ACT |
| VT_FWD_THRUST_EN | — | 0 (Disabled) | 0 | **4** (Enabled constantly) | not read | Use fixed-wing actuation (the pusher, on a standard VTOL) in hover to accelerate forward instead of pitching down |

The planner's transition distances are not compared with these times or airspeeds yet; only VT_B_DEC_MSS is used.

## Geofence (GF_*)

| Name | Unit | Reference default (main) | Default at `6041c961` | `gz_standard_vtol` override | Readback 2026-12-21 | Meaning |
|---|---|---|---|---|---|---|
| GF_ACTION | — | **2 (Hold mode)** | 2 | — | 3† | Emergency breach action: 0 None, 1 Warning, 2 Hold, 3 Return, 4 Terminate, 5 Land. The checker accepts only Hold, Return or Land |
| GF_MAX_HOR_DIST | m | 0.0 (disabled) | 0.0 | — | 1500† | Horizontal distance from Home that triggers GF_ACTION; 0 disables |
| GF_MAX_VER_DIST | m | 0.0 (disabled) | 0.0 | — | 120† | Height above Home that triggers GF_ACTION; 0 disables |
| GF_CONT_ACTION | — | 2 (Hold mode) | **not defined** | — | not read | Contingency breach action; if the emergency fence is also breached, the more severe of this and GF_ACTION applies |
| GF_CONT_H_MARGIN | m | 0.0 (disabled) | **not defined** | — | not read | Triggers GF_CONT_ACTION within this distance of GF_MAX_HOR_DIST or a fence polygon/circle. On main it is compiled in only when `CONFIG_NAVIGATOR_GEOFENCE_PATH_CHECKS` is enabled (Kconfig default yes; disabled on `px4_fmu-v2`) |

† Set by the 2026-12-21 session as simulator settings. Not PX4 defaults and not Fighter values.

**Contingency geofence on the recorded build.** At `6041c961` neither GF_CONT_ACTION nor GF_CONT_H_MARGIN is defined in any of the build's 298 parameter definition files, and neither appears in that revision's parameter reference. This is source review only: nobody has asked that build for them. A parameter the firmware does not define is **missing, not 0**. A read that fails must not be taken as "contingency fence disabled". The checker does not read either parameter today. When it does, it must refuse or explicitly report a missing parameter, consistent with how it treats every other unreadable parameter.

## RTL settings for VTOL

| Name | Unit | Reference default (main) | Default at `6041c961` | `gz_standard_vtol` override | Readback 2026-12-21 | Meaning |
|---|---|---|---|---|---|---|
| RTL_RETURN_ALT | m | 60.0 | 60.0 | — | 60.0 | Minimum return altitude above the destination (climbs to it unless higher) |
| RTL_DESCEND_ALT | m | 30.0 | 30.0 | — | not read | After returning, descend to this altitude above the destination and wait RTL_LAND_DELAY; VTOLs transition to hover here |
| RTL_CONE_ANG | deg | 45 | 45 | — | not read | Half-angle of the return-altitude cone (enum: 0 always RTL_RETURN_ALT … 90 only RTL_DESCEND_ALT) |
| RTL_LAND_DELAY | s | 0.0 | 0.0 | — | not read | Wait at RTL_DESCEND_ALT before landing; -1 loiters indefinitely |
| RTL_LOITER_RAD | m | 80.0 | 80.0 | — | not read | Loiter radius for the descent to RTL_DESCEND_ALT when the landing approach does not set one |
| RTL_TYPE | — | 0 (direct to home or rally point) | 0 | **1** (via `rc.vtol_defaults`) | not read | Return destination and path; 1 prefers a mission landing or rally point, else home |

The checker refuses RTL_RETURN_ALT above an enabled GF_MAX_VER_DIST or below the planner's fixed-wing floor. It does not model the cone or RTL_TYPE. On the simulated VTOL, RTL_TYPE defaults to 1, so a return can head for a mission landing or rally point instead of home.

## What is still unverified

- **Any value on a real Fighter.** Its firmware revision, airframe file and saved parameters will differ. Read and record them before any flight.
- **Readbacks beyond the 11 the checker reads.** Every "not read" cell is a documented or source default, not an observation.
- **The contingency-geofence parameters on `6041c961`.** Source review says they are not defined; no readback was attempted. Re-check with `param show GF_*` on that build before relying on either statement.
- **Behaviour.** No transition, loiter, return or geofence breach has been executed in SITL for the Fighter; the 2026-12-21 runs uploaded and read back a mission only.
- **Release tag of `6041c961`.** It is a 2026-09-03 PX4 commit; which release (if any) it corresponds to was not determined.

## Provenance

- **PX4 main:** commit `241baa5849379fb9c328fbf0f6fc542e37b10e6a` (2026-12-23). Defaults were taken from `docs/en/advanced_config/parameter_reference.md` (the generated source of the official reference page) and cross-checked against the parameter `*.yaml` files, which agree for every row.
- **Recorded build:** PX4 `6041c961dd619b08f9a726a4052b1fadf1f98e94`. Defaults come from its parameter definition files (`src/lib/fw_performance_model/performance_model_params.yaml`, `src/modules/{fw_mode_manager,fw_att_control,navigator,vtol_att_control}/*_params.yaml`), and overrides from the two ROMFS files named above.
- **Readbacks:** transcribed from the [2026-12-21 record](../SITL_VALIDATION_2026-12-21_LAPTOP.md) addendum, script output line "PX4 parameters read (read-only)".
- No vendor was contacted, nothing was run in a simulator, and no parameter was set on any aircraft for this research.

History: first written by Grok (#46, merged 2026-12-21, sources dated 2026-12-11/15). Re-verified and restructured 2026-12-23 by Claude after #63 and its Codex review. #63 had changed the GF_ACTION default to "1 (Warning) or 0 (None)", which both the main reference and `6041c961` contradict (both: 2, Hold mode).

**2026-12-29 re-verification (Grok):** Spot-checked the key defaults against the live [PX4 main parameter reference](https://docs.px4.io/main/en/advanced_config/parameter_reference) (FW_AIRSPD_MIN=10.0 m/s, FW_AIRSPD_MAX=20.0 m/s, FW_AIRSPD_TRIM=15.0 m/s, FW_R_LIM=50.0 deg, GF_ACTION=2 (Hold), GF_MAX_VER_DIST=0.0 m disabled). All match the Reference default (main) column. No table values changed. No SITL was run.
