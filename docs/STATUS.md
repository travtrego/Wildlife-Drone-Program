# Program status

Last reconciled: **2026-12-03** against main `8035eb4` (PRs through #39). This page is a dated status snapshot; issue and PR state can change.

| Workstream | Established evidence | Next gate | Tracker |
|---|---|---|---|
| X500 hardware | Stock hardware baseline and staged plan; no completed hardware acceptance record in this repo | Inventory, assembly, props-off avionics, then repeatable manual/reference flights and logs | [#1](https://github.com/travtrego/Wildlife-Drone-Program/issues/1) |
| X500 flight layer (SITL) | Waypoint upload/read-back and the monitored waypoint flight passed one nominal headless SITL run ([2026-11-01](SITL_VALIDATION_2026-11-01.md)); monitor failure endings ran once (afternoon record). PX4-limit check, return/landing watch, mission trace and fault injection are unit-tested only | Laptop SITL session over the [checklist](../simulation/mavsdk/SITL_SESSION_CHECKLIST.md) Part A, recorded | [#4](https://github.com/travtrego/Wildlife-Drone-Program/issues/4) |
| Fighter hardware | Candidate 4+1 architecture; measurements not recorded | Exact revision, bare mass, mounts, prop/bay clearances and CG before propulsion freeze | [#2](https://github.com/travtrego/Wildlife-Drone-Program/issues/2) |
| Coyote | Requirements and owner decisions through 2026-11-08 in [DECISIONS.md](../coyote/DECISIONS.md); candidate architecture; preliminary feasibility study (pre-decision configuration) and a screening [endurance model](../coyote/model/README.md) (X8 G2 power curve not yet transcribed) | **Procurement HOLD:** revision-specific geometry, full installed mass/CG, optics, power/current and endurance evidence (gates G1–G6) | [#3](https://github.com/travtrego/Wildlife-Drone-Program/issues/3) |
| Coyote R6 delegation (companion) | Telemetry, delegation, action gate, grant command/reply and ground alerts unit-tested. SITL observations 2026-11-08: grant/revoke/refusal loop on the ground via a second plain-MAVLink link (PX4 SIH), and one grant held in a 3 m Gazebo hover revoked with the alert on LAND ([records](VALIDATION.md)) | SITL revocation on RTL in the air, pilot takeover in the air and link loss; QGroundControl alert display | [Autonomy README](../coyote/autonomy/README.md) |
| Coyote perception | [Plan](../coyote/PERCEPTION_PLAN.md) and a candidate sighting record with human-review rules, unit-tested only; no model, dataset or survey imagery | First survey imagery: are identifying marks readable at a non-disturbing distance? Sighting storage (owner decision pending merge in [#40](https://github.com/travtrego/Wildlife-Drone-Program/pull/40)) | [Perception README](../coyote/perception/README.md) |
| ROS 2 / shared mission system | Architecture and planned modules only; nothing promoted to `shared/` beyond SITL configuration helpers | Shared-code rule in [architecture](ARCHITECTURE.md) | [Architecture](ARCHITECTURE.md) |

## What the simulation result establishes

The SITL records (September 3, November 1 and November 8) are simulation observations on one laptop and one cloud session, not hardware, real flight or a second fresh-machine reproduction. See [validation evidence](VALIDATION.md) for each record's revision and limits.

## Coyote decisions awaiting evidence or owner choice

Use [DECISIONS.md](../coyote/DECISIONS.md) for requirements, candidate status, procurement gates and pending alternatives. The owner made dispositions on its proposals on 2026-10-18; the feasibility tables and `bom.csv` still describe the earlier October 15 configuration until recalculated. See [review register](../coyote/reviews/README.md).

## Update rule

Update this page when a stage changes, citing the relevant revision and evidence. Do not check off a hardware milestone from a plan, a vendor specification or a successful CI run. Keep detailed calculations and requirements in their authoritative files rather than copying them here.
