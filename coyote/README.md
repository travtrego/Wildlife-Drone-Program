# Coyote

Six-rotor wildlife research and multi-sensor robotics aircraft. **Procurement HOLD** (one exception, 2026-12-20: a single fold joint and arm tube to measure).

## Read in this order

1. [Requirements, decisions and open gates](DECISIONS.md) — authoritative current design record.
2. [Component ledger guide](BOM.md) and [CSV](bom.csv) — candidate components, quantities, mass assumptions and unknowns.
3. [Coyote-1700 frame](frame/README.md) — frame design record, parts ledger, drawings, proposal PDF and the mistake-proof [assembly guide](frame/ASSEMBLY.md).
4. [Endurance model](model/README.md) — regenerating mass and hover-endurance screening, current scenario 2026-12-20.
5. [Engineering feasibility](ENGINEERING_FEASIBILITY.md) — original screening method/results and limitations (E616P era).
6. [Platform master report](PLATFORM_MASTER_REPORT.md) — detailed integration rationale, historical decisions and vendor questions (E616P era).
7. [Review register](reviews/README.md) — supplied desk review, proposals and unresolved claims.
8. [Program validation evidence](../docs/VALIDATION.md) — simulation versus hardware qualification.

The full sensor suite stays permanently installed. The frame baseline is the custom **Coyote-1700** (owner decision 2026-12-20), which replaced the EFT E616P. It is a design estimate until the fit-check, weigh-in and load tests are done. No supplier rating, estimated mass or modeled flight time closes the purchase gate.

Coyote-specific perception, fusion, mounting and aircraft configuration remain planned. The machine-learning plan for detecting and individually identifying coyotes is in [PERCEPTION_PLAN.md](PERCEPTION_PLAN.md) (plan; the only code so far is a candidate sighting record with human-review rules in [`perception/`](perception/README.md), unit-tested only). Software is inherited from `shared/` only after appropriate validation; [architecture](../docs/ARCHITECTURE.md) defines the flight-control boundary.

## Where to record changes

Use [documentation ownership](../docs/DOCUMENTATION.md). Keep requirements in DECISIONS.md, component inputs in bom.csv, frame parts in frame/parts.csv, and calculated scenarios in model/ (dated scenario files). This page deliberately contains no duplicate dimension or endurance tables.
