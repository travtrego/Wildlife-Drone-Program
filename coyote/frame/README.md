# Coyote-1700 frame

> **Superseded 2026-12-22.** The owner returned to the EFT E616P frame kit as the Coyote baseline ([DECISIONS.md](../DECISIONS.md)). This record, its ledger, drawings, proposal and assembly guide are kept as a design alternative, unchanged below. The 2026-12-20 measurement-parts release (one fold joint, one arm tube) was for this frame and is no longer needed for the baseline. Nothing here was bought or built.

Custom carbon hexacopter frame for Coyote, **adopted by the owner on 2026-12-20** in place of the EFT E616P ([DECISIONS.md](../DECISIONS.md)). Frame only: structure, sensor mounts, landing gear.

**Status: design estimate.** No CAD yet. Nothing has been bought, cut, fitted, weighed or load-tested. The only purchase released is one fold joint and one arm tube to measure (see [Buy now](#buy-now-measurement-parts)). Masses come from geometry or listings, prices from listings checked 2026-12-20, and the structural numbers are hand calculations with conservative material placeholders.

## Files

| File | What it holds |
|---|---|
| [parts.csv](parts.csv) | **The frame ledger.** One row per part: installed and purchase quantities, mass and its basis, low/likely/high unit price and its basis, source ids. Purchase-only rows (tube stock, jigs, labels, test kit) have `qty_installed` 0 |
| [sources.csv](sources.csv) | Source ids S1–S31 with what each was used for and the URL, checked 2026-12-20. No vendor was contacted |
| [design.py](design.py) | Geometry, arm/leg/plate checks, arm vibration estimate, PX4 motor map, ledger loaders. `python -m coyote.frame.design` prints the summary |
| [ASSEMBLY.md](ASSEMBLY.md) | Mistake-proof step-by-step assembly guide (generated) |
| [docs/](docs/) | `Coyote-1700_Airframe_Proposal_RevB.pdf` and `Coyote-1700_Assembly_Guide_RevA.pdf` (generated) |
| [figures/](figures/) | SVG drawings and charts used by the guide and the PDFs (generated) |
| [docs_src/](docs_src/) | Generators. Assembly text lives in `assembly_content.py` |

The model scenario [../model/decisions_2026-12-20.csv](../model/decisions_2026-12-20.csv) carries the frame into the endurance model as one row; [tests/test_coyote_frame.py](../../tests/test_coyote_frame.py) checks that row equals the installed sum of `parts.csv`, that every cited source exists, and pins the geometry and check results.

## Owner decisions (2026-12-20)

1. Coyote-1700 replaces the EFT E616P as the frame baseline.
2. LiDAR: Hesai JT128, **Option B**, inverted under the rear plate.
3. **Folding arms** (RJX3763 40 mm self-locking joints or equivalent).
4. Buy **one** fold joint and **one** arm tube now, to measure. Everything else waits.
5. Assembly must be **mistake-proof**: parts that only fit one way, color and number codes, one bag per step, photo checks.

## Geometry

| Item | Value |
|---|---|
| Layout | Hex X, PX4 airframe 6001 (Hexarotor x) |
| Wheelbase | 1700 mm motor to opposite motor |
| Props | Hobbywing MFP 30×11S, 778 mm; **72 mm** tip gap between neighbors (1600 mm would leave 22 mm) |
| Span | 2478 mm prop tip to prop tip, unfolded |
| Arms | 40×36 mm 3K carbon, about 620 mm cut (final length after measuring), folding joints at 215 mm radius |
| Center body | Two 3 mm carbon hex plates, 380 mm across corners, 63 mm apart on 12 M4 × 60 mm standoffs |
| Payload deck | Two 25 mm rails; front cross-plate with Pixy LR (port) and ZT30 (starboard) side by side; OAK-D Pro W on the bumper, 15° down; JT128 inverted under the rear plate with the radios |
| Top deck | Battery sled, ±60 mm CG trim; dual GNSS masts 280 mm apart |
| Landing gear | Four 25×21 mm legs at 20° splay to 16×14 mm skids, 600 mm track; 102 mm gimbal ground clearance; 636 mm overall height |
| Motors | Six X8 G2 **D40** (three CW kits, three CCW kits) |

PX4 Hexarotor x motor map, from `6001_hexa_x` (KM −0.05 marks the CW rotors) [S29, S30]:

| Motor | Position | Spins | Arm tape |
|---|---|---|---|
| M1 | right | CW | green |
| M2 | left | CCW | blue |
| M3 | front-left | CW | green |
| M4 | rear-right | CCW | blue |
| M5 | front-right | CCW | blue |
| M6 | rear-left | CW | green |

QGroundControl's Actuators picture is the final check (assembly step 12).

## Screening results

From `python -m coyote.frame.design` and the model scenario (conservative profile). Rerun after any ledger change.

| Item | Result |
|---|---|
| Frame mass, installed | 5.916 kg (E616P frame + structure placeholder: 7.61 kg) |
| Frame cost incl. 10% contingency | $3,109 likely; $2,188 to $4,213 |
| Arm at full 17.5 kg thrust | 109 N·m, 50.4 MPa, 6.2 mm tip deflection, safety factor 5.9 (300 MPa allowable, E = 55 GPa) |
| Arm at 1.5× proof load | Safety factor 4.0 |
| Arm first bending mode | About 26.5 Hz, against about 33 Hz hover once-per-rev |
| Takeoff with Neo 33Ah | 22.66 kg (50.0 lb), 5.0 lb under the R9 line; 25.0 min modeled hover; about 55 A hover, so R10 asks for about 110 A continuous |

Limits: hover-only model on the original X8 curve, catalog and calculated masses, placeholder carbon properties. The proof test (T2), weigh-in (T5) and vibration survey (T8) decide, not these numbers.

## Mistake-proofing

Every feature exists so that a wrong assembly either won't fit or looks wrong immediately. Full table and the step-by-step guide: [ASSEMBLY.md](ASSEMBLY.md).

- Plates keyed: top 1 notch, bottom 2 notches, FWD arrow cut through, one standoff hole moved 6°.
- Notch count beside each joint pad = motor number. Arm labels match.
- Arms color-banded by rotation: green = CW (M1, M3, M6), blue = CCW (M2, M4, M5).
- One numbered hardware bag per step; a left-over part means STOP.
- Only M4 (structure) and M3 (everything else); torque screwdriver at 2.2 / 1.0 N·m.
- Printed jigs for cutting, depth, the single rivet hole, motor level and skid spacing.
- Plywood or ABS fit-check before any carbon is cut; dummies before real sensors.
- No glue anywhere; witness marks on every clamp; photo checkpoints.

## Buy now: measurement parts

Released 2026-12-20 as the only exception to the procurement hold. About $110 plus shipping.

| Part | Price | Link |
|---|---|---|
| RJX3763 40 mm folding arm connector, self-locking (S13) | $55.99, 248 g | <https://www.rjxhobby.com/rjx-1pcs-40mm-folding-arm-carbon-tube-connector-clip-self-lock-folding-rack-parts-for-rc-agriculture-uav-drone> |
| WHABEST 3K carbon tube 40 × 36 × 1000 mm (S16) | about $52.49 | <https://www.ebay.com/itm/292111316570> |

Fallbacks: RJX3156 joint (S14); Amazon WHABEST tube (S17). When they arrive, weigh both and send photos with a ruler plus: bolt hole spacing both ways, hole size, socket depth, body height, tube OD and ID. Later, the X8 G2 is bought as three CW and three CCW kits (S31).

## Validation ladder

| Step | Evidence | Status |
|---|---|---|
| Measure joint and tube | Photos and dimensions | Waiting for parts |
| CAD, DXF, jigs, assembly guide Rev B | Files in repo; screw lengths and fold direction filled in | Not started |
| T1 fit-check (plywood/ABS + dummies) | Photo set, clearance notes | Not started |
| Order carbon and remaining parts | Owner approval required | On hold |
| T2 arm proof, T3 twist, T4 tap test | Recorded loads, deflection, set, frequency | Not started |
| Build per [ASSEMBLY.md](ASSEMBLY.md); T5 weigh-in, T6 CG, T7 motor map | Weighed ledger, model rerun, QGC check | Not started |
| T8 tethered hover vibration survey | PX4 logs, after X500 under R8 | Not started |

## Regenerating the documents

```bash
pip install -e ".[docs]"           # matplotlib + reportlab
python -m coyote.frame.docs_src.build
```

Writes `figures/*.svg`, `ASSEMBLY.md` and `docs/*.pdf` from `parts.csv`, `sources.csv`, `design.py`, the model and `docs_src/assembly_content.py`. Output is reproducible (no timestamps). PNG intermediates go to `build/`, which Git ignores. CI does not install the `docs` extra; only `design.py` and its tests run there.
