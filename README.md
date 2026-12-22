# Wildlife Drone Program

Aerial robotics research across three aircraft: **X500 V2** for reference testing, **Fighter 2430 VTOL** for endurance mapping, and **Coyote** for permanently equipped wildlife sensing.

Start with [program status](docs/STATUS.md): current evidence, open work and the next gate for each aircraft.

## Find the authoritative record

| Question | Source |
|---|---|
| What is implemented, tested or still pending? | [Program status](docs/STATUS.md) and [validation evidence](docs/VALIDATION.md) |
| What does Coyote have to do? What has been decided? | [Coyote requirements and decisions](coyote/DECISIONS.md) |
| Which parts and mass assumptions are in the model? | [Component ledger](coyote/bom.csv) and [ledger guide](coyote/BOM.md) |
| What is the Coyote frame? | EFT E616P frame kit, owner-chosen 2026-12-22 ([decisions](coyote/DECISIONS.md)); the superseded custom [Coyote-1700 record](coyote/frame/README.md) is kept as an alternative |
| How were the power/endurance estimates calculated? | [Endurance model](coyote/model/README.md) (current); [engineering feasibility](coyote/ENGINEERING_FEASIBILITY.md) (original October study) |
| Where are detailed geometry, interfaces and history? | [Coyote platform report](coyote/PLATFORM_MASTER_REPORT.md) |
| What does the new desk review propose? | [Review register](coyote/reviews/README.md) |
| How should changes be maintained? | [Documentation ownership](docs/DOCUMENTATION.md) and [development workflow](docs/DEVELOPMENT_WORKFLOW.md) |

## Aircraft

| Platform | Role | Start here |
|---|---|---|
| Holybro X500 V2 | Stock reference aircraft; PX4, MAVSDK and later perception experiments | [X500](x500/README.md) |
| MFE Fighter 2430 | Separate 4+1 lift-and-cruise mapping/surveillance VTOL | [Fighter](fighter_vtol/README.md) |
| Coyote | Six-rotor wildlife research aircraft with permanent full sensor installation | [Coyote](coyote/README.md) |

Flight-critical stabilization, geofencing, battery/link failsafes, return home and pilot override belong to PX4. Companion compute requests mission actions. Planned stack: PX4, QGroundControl, MAVSDK/Python, Jetson, ROS 2 and vision/inference tools. See [architecture](docs/ARCHITECTURE.md).

## Implemented software

The default branch holds Python code that runs only against simulation and unit tests, with lint/compile/unit CI:

- `simulation/mavsdk/`: loopback-only SITL scripts (smoke mission, X500 waypoint upload and monitored waypoint flight, Coyote R6 delegation watch and ground sender).
- `x500/flight/`: the multirotor flight layer (mission upload with read-back, preflight gate, PX4-limit check, mission monitor, return/landing watch).
- `coyote/autonomy/` and `coyote/ground/`: the R6 operator-delegation chain (telemetry, delegation, action gate, grant command and reply, ground alerts).
- `coyote/model/`: the mass/endurance screening model; `coyote/frame/`: the superseded Coyote-1700 custom frame (kept as an alternative): geometry, structural screening checks and parts ledger, plus generators for its drawings, proposal PDF and assembly guide (`docs_src/`, needs the `docs` extra); `coyote/perception/`: a candidate sighting record with human-review rules.

Most of it is unit-tested only; what has run in SITL is listed in [validation evidence](docs/VALIDATION.md). Perception models, ROS 2 integration and real-aircraft autonomy remain planned.

Simulation sessions are recorded in `docs/SITL_VALIDATION_*.md` (September 3, November 1 and November 8, 2026). This is simulation evidence only, not hardware or real-flight validation. [Validation evidence](docs/VALIDATION.md) records the exact revision and limits.

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev,sim]"
pytest
```

For simulator setup and the distinction between the scaffold and validated branch, use the [MAVSDK guide](simulation/mavsdk/README.md).

Promote software through lint -> unit tests -> SITL -> props-off bench -> controlled reference flight -> logged review -> release. Reusable modules belong in `shared/` after appropriate validation; aircraft-specific work stays in its aircraft directory. Raw flight logs, large media, datasets, model binaries and credentials stay outside Git; retain evidence manifests and summaries.
