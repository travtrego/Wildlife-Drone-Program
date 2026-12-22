# Coyote requirements and decisions

Maintained design record. Reconciled **2026-10-17** from the October 15 baseline and supplied desk review; **owner decisions of 2026-10-18**, **2026-12-20** (Coyote-1700 frame) and **2026-12-22** (frame baseline back to the EFT E616P) applied below (see decision history).

## Established requirements

| ID | Requirement | Acceptance evidence still needed |
|---|---|---|
| R1 | Six-rotor Coyote; distinct from Fighter VTOL and X500 | Exact layout, propulsion and control configuration |
| R2 | Full sensing suite permanently installed; no routine mission swaps/removals to meet mass limits | Dimensioned installation, weighed mass, CG and field-of-view study |
| R3 | Sony high-resolution RGB stills camera, a permanently installed stabilized zoom/thermal/rangefinder gimbal (telephoto and thermal capability live here), OAK-D-class depth, JT128-class LiDAR, RTK, Jetson-class compute and Pixhawk-class autopilot | Exact SKUs, electrical/data interfaces and science performance, including resolving identifying marks at the operating stand-off distance |
| R4 | Build a population database of individually identified coyotes from weekly survey runs over Island Park (Portsmouth, RI) and nearby marshes (not Common Fence Point); also supports mapping, perception and autonomy research. Identification is human-confirmed; documentary-grade video is not required | Defined individual-ID criteria, database schema, stand-off distance, survey route and field/permit protocol |
| R5 | At least 20 minutes usable flight with all hardware installed, landing with at least 25% battery remaining; 25–30 minutes is a stretch goal | Representative logged hover/mission qualification |
| R6 | PX4 retains stabilization, geofence, battery/link failsafes, return home and pilot override; Jetson requests mission actions. Companion authority (`operator_delegated`) is granted by a ground-station command and is revoked on any PX4 failsafe, telemetry-link loss or pilot takeover; it returns only when the operator re-sends the command. The ground station notifies the operator, with the reason, whenever authority is revoked. The command may be sent on the ground before takeoff and covers one flight. With the operator on site, the Jetson may request the takeoff after the operator arms; the Jetson never arms the vehicle (2026-10-20) | Configuration and failure-mode testing, including SITL tests of each revocation path and the notification |
| R7 | Required sensor concurrency must be supported | Peak power, cooling, bandwidth, storage and synchronization budgets |
| R8 | Simulation and appropriate X500/bench validation precede promotion to Coyote | Versioned test records; see [evidence index](../docs/VALIDATION.md) |
| R9 | Takeoff mass below 55 lb (24.9 kg), so operations stay under normal Part 107 rules without an exemption | Weighed, fully equipped aircraft with the selected battery |
| R10 | Battery selected by current first: continuous discharge rating at least about 2× hover current (about 130 A on current estimates), then capacity | Pack datasheet plus measured hover/peak current and temperature |

Installed mass and drag apply even when a sensor is off. Average power/heat depend on duty cycle; electrical and cooling design must cover required simultaneous operation.

## Candidate decisions, not procurement approval

| Item | Current engineering baseline | Status |
|---|---|---|
| Frame | EFT E616P industrial frame kit with battery tray, six-arm folding hex, bought from EFT's own store ([listing](https://www.store.effort-tech.com/products/eft-e616p-industrial-drone-frame-kit-with-battery-tray?VariantsId=10431)) | Owner-chosen 2026-12-22, replacing the Coyote-1700 (2026-12-20). Listing checked 2026-12-22: $479, in stock; options colour, "40×380 mm" or "35×380 mm" (meaning not stated) and AS150/AS150U/XT90 plug; contents listed as frame with built-in PDB, an "integrated motor set" and RTK fixture. Not stated: wheelbase, frame mass, prop size, bay or tray dimensions; no CAD. To be ordered as the frame only, without the motor set (propulsion bought separately). Chosen options and purchase status to be recorded when ordered. Revision, fit and performance unverified |
| RGB stills | Sony ILX-LR1 + FE 85mm F1.8 on Gremsy Pixy LR | Owner-selected 2026-10-18 (P1); fit, balance, interfaces and installation unverified |
| Zoom / thermal / rangefinder | SIYI ZT30-class integrated gimbal | Owner-selected 2026-10-18 (P1); also provides the permanent thermal capability. Optical/thermal performance for coyote ID unverified |
| Thermal (dedicated) | FLIR Boson+ 640-class | Dropped 2026-10-18; integrated ZT30-class thermal used instead (no radiometric data requirement) |
| Depth / LiDAR | OAK-D Pro W / Hesai JT128 | JT128 owner-selected 2026-12-20 (unchanged). Its Option B position (inverted under the Coyote-1700 rear plate) and the OAK-D front-bumper mount were Coyote-1700 locations; mounting on the E616P is open. Blind zones, occlusion by legs and gimbals, and calibration open |
| Compute / autopilot / navigation | Orin NX 16GB / Pixhawk 6X / F9P classes | Exact assemblies and interfaces open |
| Communications | Broadband IP and independent pilot/telemetry link | Architecture selected; radios and failover open |
| Propulsion / battery | Six motors with separate ESCs and props, bought separately from the frame (owner, 2026-12-22, as for the X500); 12S packs meeting R10 | Exact motors, ESCs and props open. The model still uses Hobbywing X8 G2 mass (P2, 2026-10-18) with the original X8 power curve as a stand-in; the X8 G2 is an integrated motor+ESC+prop unit, so a separate motor/ESC choice replaces that model input and needs its own thrust/current data and a motor-out check. Pack unselected |

The former T7 + original SEL70200G arrangement is superseded by the P1 split setup; original SEL70200G and extending SEL70200G2 must still not be silently interchanged if it is revisited. Component masses and sources belong in [bom.csv](bom.csv).

## Procurement gates — all remain open

| Gate | Required proof |
|---|---|
| G1 — geometry | E616P as delivered: kit inventory, exact revision, and measured or drawn wheelbase, arm length, center bay, battery tray, landing gear and gimbal clearances (no CAD is offered; listings disagree, see below) |
| G2 — imaging | Sony/85mm/Pixy LR balance and full-axis sweep; ZT30-class gimbal mounting, power and data; resolution of identifying marks at stand-off distance (owner skipped the pre-purchase target test on 2026-10-18; see risk below) |
| G3 — permanent layout | Full mounts, CG envelope, rotor/FOV occlusion, vibration, weather protection and maintainability |
| G4 — propulsion/power | Exact thrust/current curves and continuous/peak/thermal limits for the chosen motors, ESCs and props; motor mount and clamp fit on the E616P arms; motor-out margin at full installed mass; protected rails; battery sag/BMS/connector and reserve |
| G5 — sensing/data | Thermal SKU/FOV/pointing; timebase, calibration, interfaces, throughput, recording and cooling |
| G6 — operations | Feasible useful duration, applicable operating pathway, site/wildlife constraints, pilot control and progressively qualified tests |

See [feasibility](ENGINEERING_FEASIBILITY.md) for the original screening calculations (E616P, October 15 configuration). The current model scenario is the 2026-10-18 one (E616P frame, catalogue 6.41 kg plus a 1.20 kg structure placeholder): its conservative profile *predicts* at least 20 minutes of hover only for the Neo 33Ah and 36Ah packs, and the 36Ah pack sits close to the R9 limit ([model/README.md](model/README.md)). That is a hover-only screening prediction on the original X8 curve, not R5 evidence: R5 needs useful flight with everything installed and a 25% landing reserve, shown by logged tests.

## Conflicting specifications — unresolved

The E616P is the frame baseline again (2026-12-22), so this conflict blocks G1 again.

The October 15 sources quote E616P wheelbase around 1644/1648mm and inconsistent overall envelopes: approximately 2429×1733×599mm, 2429×2429×599mm and 1738×1517×652mm. These are conflicting historical listing claims, not interchangeable CAD dimensions. Kit inclusions and whether measurements include propellers remain unresolved. Obtain a dated exact-revision drawing before using any envelope for fit. Added 2026-12-22: a reseller listing (rcdrone.top, page copy 2026-12-19) gives a 1362 mm diagonal wheelbase, 1844×1844×628 mm unfolded, 6.5 kg frame and 29×11 in props, which disagrees with the 1644/1648 mm figures; EFT's own store listing states none of these. Measure the delivered frame before any fit or prop-clearance work.

Gimbal payload rating does not establish geometric compatibility. T7 depth is referenced from camera CG; total camera+lens length alone neither proves fit nor disproves it. Motor-out safety likewise cannot be inferred from five motors' summed maximum thrust.

## Review proposals — owner dispositions 2026-10-18

The [supplied review](reviews/README.md) proposed:

| ID | Proposal | Disposition / required evaluation |
|---|---|---|
| P1 | Sony/Pixy LR/85mm stills plus permanent SIYI ZT30 zoom/thermal gimbal | **Adopted** 2026-10-18; Boson+ dropped. Resolution target test skipped by owner choice |
| P2 | X8 G2 mass/curve in place of original X8 screening input | **Adopted as model input** 2026-10-18, pending clamp fit and exact SKU/source reconciliation |
| P3 | Select battery by current first; proposed >=130A continuous | **Adopted** as R10, 2026-10-18 |
| P4 | More conservative energy/load assumptions and >=20min useful target; 25–30min stretch | **Adopted** as revised R5, 2026-10-18 |
| P5 | Machine-readable BOM and regenerating model | **Adopted** 2026-10-18; CSV ledger exists, executable model to follow in a separate change |
| P6 | Funder/procurement eligibility review if applicable | **Not applicable** 2026-10-18: personally funded. Revisit if grant or agency funding is added |

The owner confirmed on 2026-10-18 that the goal is a population database of individual coyotes from weekly runs (R4). Proposed human-confirmed identification and fox-study comparisons are research inputs, not demonstrated coyote-ID capability.

**Open risk:** the owner chose to skip the pre-purchase resolution test. Nothing yet shows the selected cameras resolve identifying marks (ear notches, scars, muzzle/chest/leg coat detail) at a stand-off distance that avoids disturbing coyotes. Review the first real survey imagery before further imaging purchases.

## Decision history

- October 14: E616P preferred candidate; full suite permanent, no mission swaps.
- October 15: original Sony 70–200/T7 preferred for evaluation; feasibility study and review brief prepared.
- October 17: documentation consolidated; supplied October 15 desk review registered. No component substitution, purchase approval, changed endurance target or hardware validation.
- October 18 (owner, Travis): R4 survey goal and area, R5 ≥20 min with 25% reserve, R6 ground-station delegation with revocation and notification, new R9 (<55 lb) and R10 (battery current rule); P1 split camera adopted and Boson+ dropped; P2 X8 G2 model input; P5 model approved; P6 not applicable; resolution test skipped. Action-gate limits stay development placeholders until PX4 geofence/battery parameters are set. Procurement gates remain open; no purchase approved. Working list: project file `coyote/open-decisions.md`.
- October 20 (owner, Travis): R6 delegation may be granted on the ground before takeoff (one flight per grant). Option 1 adopted: with the operator on site, the Jetson may request takeoff once the operator has armed; arming stays with the operator. Unattended or docked launches are not adopted.
- October 21 (owner, Travis): X500 scope is waypoint autonomy only (no Jetson, perception or AI mission logic). For R8, X500 validation covers the shared multirotor flight layer; Coyote perception/AI logic is validated in simulation and then on Coyote itself.
- November 12 (owner, Travis): sightings database storage (R4) is a single local database file (SQLite) on the owner's laptop for sighting and review records, with imagery on an external hard drive and referenced from each record by location and SHA-256. Table layout, backup copy, the review tool and what counts as a confirmed individual remain open. Moving to a hosted database later is not ruled out. Also: the X500 PX4 RTL return altitude is not limited to the companion ceiling ("the higher the better"); it must stay inside the enabled PX4 vertical geofence, which the flight script already checks.
- November 6 (owner, Travis): shared flight layer refuses a mission while the PX4 geofence is disabled (`GF_MAX_HOR_DIST`/`GF_MAX_VER_DIST` = 0) or `GF_ACTION` is not Hold, Return or Land (PR #30). R6 grant command: a ground-side script/app increments the grant sequence on each send, keeping the new-command-only replay rule; a fixed QGroundControl button is not used (PR #29). Real-aircraft geofence values and whether Terminate is acceptable stay open.
- November 8 (owner, Travis): Coyote will use machine learning and computer vision to help identify individual coyotes; plan in [PERCEPTION_PLAN.md](PERCEPTION_PLAN.md). R4 unchanged: identification stays human-confirmed.
- November 8 (owner, Travis): the Jetson receives the R6 grant command on a separate plain-MAVLink listener alongside MAVSDK (after PX4 SIH SITL showed MAVSDK's subscription drops the forwarded command). How the real Pixhawk-to-Jetson second link or router is built stays open.
- December 20 (owner, Travis): (1) the custom **Coyote-1700** frame replaces the EFT E616P as the frame baseline ([frame/README.md](frame/README.md)); (2) LiDAR is the **Hesai JT128, Option B**, inverted under the rear; (3) **folding arms**; (4) one RJX3763 fold joint and one 40×36×1000 mm arm tube may be bought now to measure, as the only exception to the procurement hold; (5) assembly must be **mistake-proof** for a builder with little hands-on experience ([frame/ASSEMBLY.md](frame/ASSEMBLY.md)). Requirements R1–R10 unchanged. Model scenario [model/decisions_2026-12-20.csv](model/decisions_2026-12-20.csv) replaces the frame and structure rows with the frame ledger. All gates stay open; no other purchase approved.
- December 21 (owner, Travis): R6 authority becomes a **renewable lease**. The ground tool re-sends its grant about once a second. The companion keeps `operator_delegated` only while renewals keep arriving, and drops it when none has arrived for **3 s**. That 3 s is a placeholder until the real telemetry radio's packet gaps are measured at survey range, and it is chosen to stay below PX4's data-link-loss timeout (`COM_DL_LOSS_T`; the PX4 docs give a 10 s default, not checked on the Coyote firmware). Expiry is a revocation like any other: sticky, with the ground alert, and recovered only by a fresh explicit grant. The companion sends PX4 nothing on expiry; PX4 keeps control. This closes the gap from the 2026-12-21 audit, where a *silent* command link never revoked. Not implemented (Coyote work paused). Acceptance evidence: SITL showing expiry on silence, and only a fresh grant restoring authority, then measured radio gaps to set the number. The R6 requirement text above is unchanged pending the owner's wording.
- December 22 (owner, Travis): the frame baseline returns to the **EFT E616P**, as the industrial frame kit with battery tray from EFT's own store ([listing](https://www.store.effort-tech.com/products/eft-e616p-industrial-drone-frame-kit-with-battery-tray?VariantsId=10431)), replacing the Coyote-1700 adopted on 2026-12-20. The Coyote-1700 design record stays in [frame/](frame/README.md) as a superseded alternative, not deleted. Unchanged: the Hesai JT128 choice, folding arms (the E616P folds), and mistake-proof assembly as a goal for the payload installation. The 2026-12-20 purchase exception (one fold joint and one arm tube) was for measuring the Coyote-1700 and is no longer needed for the baseline. The model scenario returns to [model/decisions_2026-10-18.csv](model/decisions_2026-10-18.csv). Propulsion is bought separately, motors and ESCs on their own as for the X500 (owner, 2026-12-22), so the kit is ordered without its "integrated motor set"; which motors, ESCs and props is an open owner choice (the X8 G2 model input is an integrated motor+ESC+prop unit, so a separate motor/ESC set is a different propulsion choice and needs its own thrust/current data). Kit options (arm size, plug) and purchase status are recorded when the owner orders. Requirements R1–R10 unchanged. Gates G1–G6 stay open.

Accepted future changes need date, owner decision, affected requirement, exact variant/source and acceptance evidence. [Issue #3](https://github.com/travtrego/Wildlife-Drone-Program/issues/3) tracks execution; this file owns the maintained requirements and decisions.
