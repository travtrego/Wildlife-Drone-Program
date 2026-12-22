# Coyote

Six-rotor wildlife research and multi-sensor robotics aircraft. **Procurement HOLD**, except the frame: the owner chose the EFT E616P frame kit on 2026-12-22 (see [DECISIONS.md](DECISIONS.md)).

## Read in this order

1. [Requirements, decisions and open gates](DECISIONS.md) — authoritative current design record.
2. [Component ledger guide](BOM.md) and [CSV](bom.csv) — candidate components, quantities, mass assumptions and unknowns.
3. [Coyote-1700 frame](frame/README.md) — custom frame design record, **superseded 2026-12-22** by the EFT E616P; kept as an alternative (parts ledger, drawings, proposal PDF, assembly guide).
4. [Endurance model](model/README.md) — regenerating mass and hover-endurance screening; current scenario 2026-10-18 (E616P frame).
5. [Engineering feasibility](ENGINEERING_FEASIBILITY.md) — original screening method/results and limitations (E616P, October 15 configuration).
6. [Platform master report](PLATFORM_MASTER_REPORT.md) — detailed integration rationale, historical decisions and vendor questions (E616P, October).
7. [Review register](reviews/README.md) — supplied desk review, proposals and unresolved claims.
8. [Program validation evidence](../docs/VALIDATION.md) — simulation versus hardware qualification.

The full sensor suite stays permanently installed. The frame baseline is the **EFT E616P** frame kit (owner decision 2026-12-22, bought from EFT's store as the frame only; motors and ESCs bought separately). It replaced the custom Coyote-1700 chosen on 2026-12-20. Its dimensions are unverified until the delivered frame is measured. No supplier rating, estimated mass or modeled flight time closes the purchase gate for anything else.

Coyote-specific perception, fusion, mounting and aircraft configuration remain planned. The machine-learning plan for detecting and individually identifying coyotes is in [PERCEPTION_PLAN.md](PERCEPTION_PLAN.md) (plan; the only code so far is a candidate sighting record with human-review rules in [`perception/`](perception/README.md), unit-tested only). Software is inherited from `shared/` only after appropriate validation; [architecture](../docs/ARCHITECTURE.md) defines the flight-control boundary.

## Where to record changes

Use [documentation ownership](../docs/DOCUMENTATION.md). Keep requirements in DECISIONS.md, component inputs in bom.csv (the superseded Coyote-1700 parts stay in frame/parts.csv), and calculated scenarios in model/ (dated scenario files). This page deliberately contains no duplicate dimension or endurance tables.
