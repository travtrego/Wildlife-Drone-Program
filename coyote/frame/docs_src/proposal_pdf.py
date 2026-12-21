"""Build the Coyote-1700 airframe proposal PDF (Rev B). Every number comes from the repo."""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Spacer,
)

from coyote.frame.design import (
    CONTINGENCY,
    DEFAULT,
    MOTORS,
    G,
    arm_check,
    arm_first_mode_hz,
    frame_cost_usd,
    frame_mass_kg,
    hover_force_per_arm_n,
    hover_rotor_hz,
    landing_leg_check,
    load_parts,
    load_sources,
    plate_joint_check,
    tip_gap_mm,
    tip_to_tip_span_mm,
)
from coyote.frame.docs_src import assembly_content as AC
from coyote.frame.docs_src.pdfkit import (
    CW,
    DARK,
    DISPLAY,
    DOCS_DIR,
    LB,
    LIGHT,
    MED,
    ORANGE,
    PNG_DIR,
    REG,
    ROOT,
    SCENARIO_NEW,
    SCENARIO_OLD,
    B,
    H,
    M,
    P,
    W,
    by_battery,
    h1,
    header_footer,
    img,
    note,
    scenario_results,
    table,
    tiles,
)
from coyote.model.endurance import load_bom

REV = "Rev B"
DATE = "2026-12-20"
PDF_NAME = "Coyote-1700_Airframe_Proposal_RevB.pdf"
MONO = "Fira-Med" if REG == "Fira" else "Courier"


def link(url: str) -> str:
    return f'<a href="{url}" color="#257de0">{url}</a>'


def code(text: str) -> str:
    return f"<font face='{MONO}'>{text}</font>"


def numbers() -> dict:
    parts = load_parts()
    old_c = by_battery(scenario_results(SCENARIO_OLD, "conservative"))
    new_c = by_battery(scenario_results(SCENARIO_NEW, "conservative"))
    new_s = by_battery(scenario_results(SCENARIO_NEW, "screening"))
    bom = {c.id: c for c in load_bom(ROOT / "coyote" / "bom.csv")}
    n33, o33 = new_c["tattu_neo_33ah"], old_c["tattu_neo_33ah"]
    return {
        "parts": parts,
        "frame": frame_mass_kg(parts),
        "old_frame": bom["frame"].mass_kg + bom["structure"].mass_kg,
        "cost": {w: frame_cost_usd(parts, w) for w in ("low", "likely", "high")},
        "subtotal": frame_cost_usd(parts, "likely", contingency=False),
        "old_c": old_c,
        "new_c": new_c,
        "new_s": new_s,
        "n33": n33,
        "o33": o33,
        "hover": arm_check(hover_force_per_arm_n(n33.takeoff_kg)),
        "full": arm_check(DEFAULT.max_thrust_kg * G),
        "proof": arm_check(1.5 * DEFAULT.max_thrust_kg * G),
        "leg": landing_leg_check(n33.takeoff_kg),
        "plate": plate_joint_check(),
        "mode": arm_first_mode_hz(),
        "mode_lo": arm_first_mode_hz(modulus_mpa=45_000),
        "mode_hi": arm_first_mode_hz(modulus_mpa=70_000),
        "rotor_hz": hover_rotor_hz(n33.takeoff_kg / 6),
        "sources": load_sources(),
    }


def _cover(n):
    def draw(c, doc):
        c.saveState()
        c.setFillColor(DARK)
        c.rect(0, 0, W, H, fill=1, stroke=0)
        c.drawImage(
            str(PNG_DIR / "cover_plan.png"),
            W - 5.35 * inch,
            1.5 * inch,
            width=5.25 * inch,
            height=5.25 * inch,
            mask="auto",
        )
        c.setFillColor(ORANGE)
        c.rect(M, H - 1.02 * inch, 0.55 * inch, 4, fill=1, stroke=0)
        c.setFont(MED, 9)
        c.setFillColor(colors.HexColor("#AEB8C1"))
        c.drawString(
            M, H - 0.85 * inch, f"WILDLIFE DRONE PROGRAM  ·  AIRFRAME PROPOSAL  ·  {REV.upper()}"
        )
        c.setFont(DISPLAY, 88)
        c.setFillColor(colors.white)
        c.drawString(M - 3, H - 2.25 * inch, "COYOTE")
        c.setFillColor(ORANGE)
        c.drawString(M - 3, H - 3.45 * inch, "1700")
        c.setFont(LIGHT, 15)
        c.setFillColor(colors.HexColor("#DDE3E8"))
        y = H - 4.0 * inch
        for line in (
            "A scratch-built carbon hexacopter frame",
            "designed around the sensor suite,",
            "not the other way around.",
        ):
            c.drawString(M, y, line)
            y -= 21
        c.setFont(REG, 9)
        c.setFillColor(colors.HexColor("#AEB8C1"))
        y -= 14
        for line in (
            "Frame only: structure, mounts, landing gear",
            f"Prepared for Travis  ·  {DATE}",
            "Adopted by owner decision 2026-12-20",
            "Drafted by Claude (junior hardware design and planning)",
        ):
            c.drawString(M, y, line)
            y -= 13
        c.setFillColor(colors.HexColor("#1A232B"))
        c.rect(0, 0, W, 1.35 * inch, fill=1, stroke=0)
        c.setFillColor(ORANGE)
        c.rect(0, 1.35 * inch, W, 2.2, fill=1, stroke=0)
        stats = [
            (f"{n['frame']:.2f} kg", "frame, all-in"),
            ("1700 mm", "wheelbase, 30 in props, folding"),
            (f"{n['n33'].takeoff_kg / LB:.1f} lb", "takeoff, Neo 33Ah, modeled"),
            (f"~${n['cost']['likely'] / 1000:.1f}k", "frame budget, likely"),
        ]
        x = M
        for big, lab in stats:
            c.setFont(DISPLAY, 26)
            c.setFillColor(colors.white)
            c.drawString(x, 0.68 * inch, big)
            c.setFont(REG, 8.5)
            c.setFillColor(colors.HexColor("#AEB8C1"))
            c.drawString(x, 0.45 * inch, lab)
            x += CW / 4
        c.restoreState()

    return draw


def story(n) -> list:
    full, proof, hover, leg, plate = n["full"], n["proof"], n["hover"], n["leg"], n["plate"]
    n33, o33 = n["n33"], n["o33"]
    margin_new = 55 - n33.takeoff_kg / LB
    margin_old = 55 - o33.takeoff_kg / LB
    r10 = 2 * n33.hover_current_a
    cost = n["cost"]
    st: list = [NextPageTemplate("body"), PageBreak()]

    # 01 -----------------------------------------------------------------------------------------
    st += h1(
        "01",
        "At a glance",
        "Coyote-1700 replaces the EFT E616P spray frame with a purpose-built carbon hex. It keeps the "
        "Hobbywing X8 G2 motors, 30-inch props and the full permanent sensor suite, drops about "
        f"{n['old_frame'] - n['frame']:.1f} kg of structure, and gives every sensor a mapped position with "
        "checked clearances.",
    )
    st.append(
        tiles(
            [
                (
                    f"{n['frame']:.2f} kg",
                    "i",
                    "Frame, all-in: arms, fold joints, plates, landing gear, payload deck, mounts, "
                    f"canopy. E616P + structure placeholder in the model: {n['old_frame']:.2f} kg.",
                ),
                (
                    f"{n33.takeoff_kg / LB:.1f} lb",
                    "o",
                    f"Takeoff with a Tattu Neo 33Ah, conservative model. {margin_new:.1f} lb "
                    f"under the 55 lb line (E616P baseline: {margin_old:.1f} lb under).",
                ),
                (
                    f"{n33.minutes:.1f} min",
                    "i",
                    "Modeled hover with a 25% landing reserve and +10% margin "
                    f"(E616P baseline: {o33.minutes:.1f} min). A prediction, not R5 evidence.",
                ),
                (
                    f"{tip_gap_mm():.0f} mm",
                    "o",
                    f"Rotor tip gap at the 1700 mm wheelbase, about "
                    f"{tip_gap_mm() / DEFAULT.prop_len_mm * 100:.0f}% of the 778 mm prop. A 1600 mm frame would leave 22 mm.",
                ),
                (
                    f"SF {full.safety_factor:.1f}",
                    "i",
                    "Arm bending safety factor at full 17.5 kg motor thrust "
                    "(conservative 300 MPa allowable).",
                ),
                (
                    f"${cost['likely'] / 1000:.1f}k",
                    "o",
                    f"Likely frame budget incl. {CONTINGENCY:.0%} contingency. "
                    f"Range ${cost['low'] / 1000:.1f}k to ${cost['high'] / 1000:.1f}k. Motors, battery, sensors and avionics excluded.",
                ),
            ]
        )
    )
    st.append(Spacer(1, 10))
    st.append(P("Owner decisions, December 20, 2026", "h2"))
    st.append(
        table(
            [
                ["#", "Decision", "Where it's recorded"],
                [
                    "1",
                    "Adopt Coyote-1700 in place of the EFT E616P frame baseline",
                    f"{code('coyote/DECISIONS.md')}, model scenario {code('decisions_2026-12-20.csv')}",
                ],
                [
                    "2",
                    "LiDAR: Hesai JT128, Option B (inverted under the rear)",
                    f"{code('coyote/DECISIONS.md')}",
                ],
                ["3", "Folding arms", f"{code('coyote/frame/parts.csv')}"],
                [
                    "4",
                    "Buy one fold joint and one arm tube now to measure (hold exception)",
                    "Section 12 of this proposal",
                ],
                [
                    "5",
                    "Assembly must be mistake-proof",
                    f"Section 13 and {code('coyote/frame/ASSEMBLY.md')}",
                ],
            ],
            [0.3 * inch, 3.6 * inch, 3.2 * inch],
        )
    )
    st.append(Spacer(1, 8))
    st.append(P("What it still isn't", "h2"))
    st += B(
        [
            "<b>Not a full purchase approval.</b> Only the two measurement parts are released. The rest of the frame waits for "
            "the measured joint, the CAD and the plywood fit-check.",
            "<b>Not weighed.</b> Masses are calculated from geometry or taken from listings. Everything gets weighed on arrival.",
            "<b>Prices move.</b> Listings checked December 20, 2026. Carbon plate prices are estimates until a DXF is uploaded "
            "for an instant quote. No vendor was contacted.",
            "<b>Screening model.</b> Hover only, using the original X8 power curve as a stand-in for the X8 G2 (a known repo gap).",
        ]
    )

    # 02 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "02",
        "Mission fit",
        f"Traced against the requirements in {code('coyote/DECISIONS.md')}. Status says what the "
        "frame does for each one, not whether the aircraft is qualified.",
    )
    st.append(
        table(
            [
                ["Req", "What it asks", "How Coyote-1700 answers", "Status"],
                [
                    "R1",
                    "Six-rotor aircraft, distinct from Fighter VTOL and X500",
                    "Hex X, 1700 mm wheelbase, six X8 G2 D40 units on 40 mm folding arms",
                    "Designed",
                ],
                [
                    "R2",
                    "Full sensor suite permanently installed",
                    "Fixed positions for every sensor; nothing removable to make weight",
                    "Designed",
                ],
                [
                    "R3",
                    "Sony stills, ZT30-class gimbal, OAK-D, JT128-class LiDAR, RTK, Jetson, Pixhawk",
                    "Mount and clearance for each (section 05)",
                    "Designed; fit-check pending",
                ],
                [
                    "R4",
                    "Weekly surveys over Island Park and nearby marshes",
                    "600 mm skid track, 102 mm gimbal ground clearance, folds for car transport",
                    "Supports",
                ],
                [
                    "R5",
                    "≥20 min usable flight, land with ≥25% left",
                    f"{n33.minutes:.1f} min predicted hover with a Neo 33Ah (conservative)",
                    "Prediction only; needs logged flights",
                ],
                [
                    "R6",
                    "PX4 keeps authority; Jetson requests actions",
                    "No frame impact. Autopilot tray on dampers at the CG",
                    "n/a",
                ],
                [
                    "R7",
                    "Sensors run concurrently (power, heat, data)",
                    "Vented avionics bay, Ø50 mm harness pass-through",
                    "Supports",
                ],
                [
                    "R8",
                    "Simulation and X500 before Coyote",
                    "First tethered hover scheduled after X500 validation",
                    "Respected",
                ],
                [
                    "R9",
                    "Takeoff mass under 55 lb (24.9 kg)",
                    f"{n33.takeoff_kg / LB:.1f} lb modeled with Neo 33Ah; {margin_new:.1f} lb margin",
                    "Supports; weigh to confirm",
                ],
                [
                    "R10",
                    "Battery continuous rating ≥2× hover current",
                    f"Hover current about {n33.hover_current_a:.0f} A, so the bar is about {r10:.0f} A (was about 130 A)",
                    "Battery choice open",
                ],
            ],
            [0.42 * inch, 2.0 * inch, 3.38 * inch, 1.3 * inch],
        )
    )
    st.append(Spacer(1, 10))
    st.append(P("Procurement gates this touches", "h2"))
    st.append(
        table(
            [
                ["Gate", "Effect"],
                [
                    "G1 Geometry",
                    "Replaces the E616P's conflicting listing dimensions with a frame we define. Closes after the fit-check is assembled and measured.",
                ],
                [
                    "G3 Permanent layout",
                    "Mounts, CG envelope, gimbal yaw sweeps, leg clearance and LiDAR placement (Option B) set at screening level.",
                ],
                [
                    "G4 Propulsion / power",
                    "Settles the X8 clamp question: X8 G2 D40 on 40 mm tubes. Thrust/current curve and the pack remain open.",
                ],
                [
                    "G2, G5, G6",
                    "Unchanged. Imaging resolution, data budgets and operations aren't frame questions.",
                ],
            ],
            [1.35 * inch, 5.75 * inch],
        )
    )
    st.append(Spacer(1, 10))
    st.append(
        note(
            "The biggest mission risk is still G2: nobody has shown the cameras can read ear notches and scars at a "
            "distance that doesn't disturb coyotes. Test imaging early, before buying the expensive payload.",
            "cool",
        )
    )

    # 03 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "03",
        "Design concept",
        "Five layers, each with one job. Structure carries load; the payload deck carries "
        "sensors; nothing does both.",
    )
    st.append(
        table(
            [
                ["Layer", "What it is", "Key numbers"],
                [
                    "Rotor ring",
                    "Six X8 G2 D40 integrated motor/ESC units on 40×36 mm carbon tubes in folding joints, 30×11 in props",
                    f"1700 mm wheelbase · 778 mm props · {tip_gap_mm():.0f} mm tip gap · rotor plane 480 mm above ground",
                ],
                [
                    "Center body",
                    "Two 3 mm carbon hex plates sandwiching six fold-joint bases, avionics bay between them",
                    "380 mm across corners · 63 mm plate spacing · 12 M4 standoffs",
                ],
                [
                    "Top deck",
                    "Sliding battery sled and dual GNSS masts",
                    "±60 mm CG trim · 280 mm GNSS baseline",
                ],
                [
                    "Payload deck",
                    "Two 25 mm rails under the bottom plate; front cross-plate with both gimbals; OAK-D on the bumper; "
                    "rear plate with the JT128 (inverted) and radios",
                    "Gimbal yaw sweeps 12 mm apart · 102 mm to ground",
                ],
                [
                    "Landing gear",
                    "Four 25 mm legs splayed to two 16 mm skids",
                    "600 mm track · 600 mm skids · 636 mm tall",
                ],
            ],
            [1.0 * inch, 3.45 * inch, 2.65 * inch],
        )
    )
    st.append(Spacer(1, 10))
    st.append(P("Design choices and why", "h2"))
    st.append(
        table(
            [
                ["Choice", "Why", "Cost of it"],
                [
                    "1700 mm wheelbase, not 1600",
                    "Hobbywing's 30×11S prop is 778 mm. On a hex, adjacent motors sit one radius apart: "
                    "1600 mm leaves 22 mm between tips, 1700 mm leaves 72 mm.",
                    f"About 0.1 kg more arm; {tip_to_tip_span_mm():.0f} mm span unfolded",
                ],
                [
                    "40 mm arm tubes, 2 mm wall",
                    "The X8 G2 ships in D35 and D40; D40 is the stiffer arm. A 2 mm wall resists clamp crush and the rivet hole.",
                    "0.33 kg more than a 1.5 mm wall",
                ],
                [
                    "Folding joints (owner decision)",
                    "A 2.5 m aircraft has to fold to fit in a vehicle and survive the drive to the marsh.",
                    "1.49 kg for six RJX3763 joints",
                ],
                [
                    "Rigid rails, damping per gimbal",
                    "ZT30 has its own anti-vibration claw; the Pixy LR gets an 8-ball plate. Avoids stacking two soft mounts.",
                    "Vibration check on first hover",
                ],
                [
                    "Gimbals side by side, forward",
                    "Both get a clear forward and oblique view; neither looks through the other.",
                    "Inward pan limited by the neighbor; set software yaw limits",
                ],
                [
                    "Battery on top, sliding",
                    "Heaviest item near the motor centroid; the slide trims CG without new holes.",
                    "Slightly higher CG",
                ],
                [
                    "JT128 Option B (owner decision)",
                    "360°×189° hyper-hemisphere. Inverted under the rear it sees ground, landing zone and horizon; "
                    "on top it mostly sees sky.",
                    "Legs and gimbals mask some sectors; mask in software",
                ],
                [
                    "Mistake-proofed parts",
                    "Notches, offset holes, color codes and jigs make wrong assembly fail to fit (section 13).",
                    "A few minutes of extra CAD",
                ],
            ],
            [1.55 * inch, 3.9 * inch, 1.65 * inch],
        )
    )

    # 04 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "04",
        "Drawings",
        "Preliminary layout from published dimensions. Final hole patterns come from the parts in hand.",
    )
    st += img(
        "plan",
        CW * 0.9,
        "Figure 1. Plan view with PX4 motor numbers. Rotor discs at Hobbywing's published 778 mm. "
        "Blue dashed items hang under the body; gray lines are the landing gear.",
    )
    st.append(PageBreak())
    st += img(
        "detail",
        CW,
        "Figure 2. Center detail, from above. Dotted circles are each gimbal's yaw sweep: Pixy LR 90.6 mm, "
        "ZT30 97.1 mm. The front arms pass about 65 mm above the gimbals.",
    )
    st.append(PageBreak())
    st += img("side", CW, "Figure 3. Side view from port. Ground line at skid bottom.")
    st.append(Spacer(1, 6))
    st += img(
        "front",
        CW,
        "Figure 4. Front view, looking aft from the nose, so port appears on the right.",
    )

    # 05 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "05",
        "Sensor integration",
        "Every R3 sensor, where it goes and how it's held. [S#] points to Appendix A.",
    )
    st.append(
        table(
            [
                ["Sensor", "Envelope and mass", "Position", "Mount", "Notes"],
                [
                    "Sony ILX-LR1 + FE 85 mm F1.8 on Gremsy Pixy LR",
                    "Gimbal 140×115×200 mm, 495 g [S5]. Lens Ø78×82 mm, 371 g [S7]",
                    "Front, port (P side of the cross-plate), 200 mm ahead",
                    "8-ball silicone damping plate [S25]",
                    "Pixy LR lists lenses 24 to 85 mm [S6]; confirm balance on the fit-check",
                ],
                [
                    "SIYI ZT30",
                    "182×140×134.5 mm incl. claw, 870 g [S8]; designed to the taller 201 mm figure",
                    "Front, starboard (S side)",
                    "SIYI quick-release claw",
                    "Yaw sweep 12 mm from the Pixy LR's at closest",
                ],
                [
                    "OAK-D Pro W",
                    "97×29.5×23.1 mm, 91 g [S9]",
                    "Front bumper, 320 mm ahead, 15° down",
                    "Printed bracket on the rail ends",
                    "Rotor plane 152 mm above it, out of the down-tilted view",
                ],
                [
                    "Hesai JT128 (adopted)",
                    "Ø62.5×73 mm, 265 g [S10]",
                    "Option B: inverted under the rear plate, 270 mm aft",
                    "Printed bracket",
                    "360°×189° FOV [S10]",
                ],
                [
                    "RTK GNSS, dual antenna",
                    "Pucks ~50 mm; masts ~20 g each [S26]",
                    "Two folding masts 60 mm aft, 280 mm apart",
                    "Mast feet on the top plate",
                    "Baseline suits dual-antenna heading",
                ],
                [
                    "Compute + autopilot",
                    "Holybro Pixhawk Jetson Baseboard: 126×80 mm, 39–45 mm tall [S11]",
                    "Avionics bay, on the CG",
                    "Tray on 4 dampers",
                    "Bay keep-out 200×140×55 mm; vent slots",
                ],
                [
                    "12S battery, 33Ah class",
                    "Neo 33Ah in the model: 5.15 kg",
                    "Top deck sled",
                    "Sled, 2 straps, rubber pad",
                    "Sled takes packs up to 260×120×140 mm",
                ],
                [
                    "IP radio + telemetry",
                    "0.5 kg allowance (repo)",
                    "Rear plate",
                    "Plate standoffs",
                    "Antennas with a clear sky view",
                ],
            ],
            [1.12 * inch, 1.55 * inch, 1.3 * inch, 1.3 * inch, 1.83 * inch],
        )
    )
    st.append(Spacer(1, 8))
    st.append(P("Center of gravity", "h2"))
    net = 247.0
    st.append(
        P(
            "Moments about the motor centroid, fore-aft: the gimbal stack, front plate, damping and OAK-D add about "
            "+481 kg·mm; the JT128 with bracket, rear plate and radios take back about −234 kg·mm. Net about "
            f"+{net:.0f} kg·mm forward, so a 5.15 kg Neo 33Ah sits about {net / 5.148:.0f} mm aft of center, inside "
            "the ±60 mm slide. The string-hang test in assembly step 11 sets the real position."
        )
    )

    # 06 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "06",
        "Center plates",
        "The part that ties everything together, and where most of the mistake-proofing lives.",
    )
    st += img(
        "plate",
        CW * 0.72,
        "Figure 5. Top plate: 1 notch, FWD arrow cut through, motor-number notches beside each pad, "
        "one offset standoff hole, battery sled slots with tick marks.",
    )
    st.append(
        table(
            [
                ["Item", "Spec"],
                [
                    "Material",
                    "3.0 mm (.118 in) 3K carbon, waterjet cut [S20]. Two plates, different by design.",
                ],
                [
                    "Outline",
                    "Hexagon, 380 mm across corners, 329 mm across flats; corners on the arms.",
                ],
                [
                    "Joint pads",
                    "Six, 4× M4 per joint per plate. Final pattern from the measured RJX3763.",
                ],
                ["Spacing", "63 mm between plate mid-planes, 12 M4 × 60 mm aluminum standoffs."],
                [
                    "Keying",
                    "Top = 1 notch, bottom = 2 notches; one standoff hole moved 6°; FWD arrow; notch count per pad = motor number.",
                ],
                [
                    "Top plate extras",
                    "Battery sled slots (±60 mm, ticks every 20 mm), GNSS mast feet, Ø50 mm harness pass-through.",
                ],
                ["Bottom plate extras", "Rail clamp holes, leg clamp holes, avionics tray holes."],
            ],
            [1.3 * inch, 5.8 * inch],
        )
    )

    # 07 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "07",
        "Structural checks",
        f"Hand calculations from {code('coyote/frame/design.py')}, screening level. "
        "The proof test in section 14 is the real gate.",
    )
    st.append(
        table(
            [
                ["Load case", "Load", "Moment", "Stress", "Deflection", "Safety factor"],
                [
                    f"Hover, {n33.takeoff_kg:.1f} kg aircraft",
                    f"{hover.force_n:.0f} N per arm",
                    f"{hover.moment_nm:.1f} N·m",
                    f"{hover.stress_mpa:.1f} MPa",
                    f"{hover.deflection_mm:.1f} mm",
                    f"{hover.safety_factor:.0f}",
                ],
                [
                    "Full motor thrust, 17.5 kg",
                    f"{full.force_n:.0f} N",
                    f"{full.moment_nm:.0f} N·m",
                    f"{full.stress_mpa:.1f} MPa",
                    f"{full.deflection_mm:.1f} mm",
                    f"{full.safety_factor:.1f}",
                ],
                [
                    "Proof test, 1.5× full thrust",
                    f"{proof.force_n:.0f} N (26.25 kg)",
                    f"{proof.moment_nm:.0f} N·m",
                    f"{proof.stress_mpa:.1f} MPa",
                    f"{proof.deflection_mm:.1f} mm",
                    f"{proof.safety_factor:.1f}",
                ],
                [
                    "Hard landing, 2.5 g, per leg",
                    f"{leg.vertical_n:.0f} N vertical, {leg.lateral_n:.0f} N side",
                    f"{leg.moment_nm:.1f} N·m",
                    f"{leg.stress_mpa:.1f} MPa",
                    "n/a",
                    f"{leg.safety_factor:.1f}",
                ],
            ],
            [1.65 * inch, 1.55 * inch, 0.85 * inch, 0.85 * inch, 0.95 * inch, 1.25 * inch],
            align_right=(2, 3, 4, 5),
        )
    )
    st.append(Spacer(1, 4))
    st.append(
        P(
            f"Arm: 40×36 mm tube, cantilever {DEFAULT.lever_mm:.0f} mm from the fold-joint pivot to the motor axis. "
            "E = 55 GPa and a 300 MPa allowable, both on the low side for roll-wrapped 3K tube.",
            "small",
        )
    )
    st.append(P("Center plate joint", "h2"))
    st.append(
        P(
            f"At full thrust each arm root becomes a {plate.couple_n:,.0f} N push-pull couple across the 63 mm spacing: "
            f"{plate.bolt_shear_n:.0f} N per M4 bolt and {plate.bearing_mpa:.0f} MPa bearing on 3 mm carbon. The weak link is "
            "the joint casting and latch, which is why every joint gets proof-tested."
        )
    )
    st.append(P("Arm vibration", "h2"))
    st.append(
        P(
            f"With the motor at the tip, the arm's first bending mode is near {n['mode']:.1f} Hz "
            f"({n['mode_lo']:.0f}–{n['mode_hi']:.0f} Hz across E = 45–70 GPa). Hover rotor speed is about "
            f"{n['rotor_hz'] * 60:,.0f} rpm ({n['rotor_hz']:.0f} Hz), scaled from Hobbywing's X8 table [S4]. The mode sits "
            "below once-per-rev, normal for large frames, and gets a tap test and PX4 vibration logs."
        )
    )
    st.append(P("Thrust margin", "h2"))
    st.append(
        P(
            f"Six X8 G2 units give 105 kg of maximum thrust against a {n33.takeoff_kg:.1f} kg aircraft, "
            f"{105 / n33.takeoff_kg:.1f}:1."
        )
    )

    # 08 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "08",
        "Mass budget",
        f"{n['frame']:.3f} kg all-in, the sum of the installed rows in {code('coyote/frame/parts.csv')}.",
    )
    st += img(
        "chart_mass",
        CW * 0.62,
        "Figure 6. Frame mass by group. Arms and fold joints are about half the frame.",
    )
    rows = [["Item", "Qty", "Each (kg)", "Total (kg)", "Basis"]]
    for p in n["parts"]:
        if p.installed_mass_kg > 0:
            rows.append(
                [
                    p.part,
                    str(p.qty_installed),
                    f"{p.mass_each_kg:.3f}",
                    f"{p.installed_mass_kg:.3f}",
                    p.mass_basis,
                ]
            )
    rows.append(
        [
            "<b>Frame total</b>",
            "",
            "",
            f"<b>{n['frame']:.3f}</b>",
            f"Replaces E616P {n['old_frame']:.2f} kg (frame + structure rows of bom.csv)",
        ]
    )
    st.append(
        table(
            rows,
            [2.6 * inch, 0.4 * inch, 0.7 * inch, 0.75 * inch, 2.65 * inch],
            align_right=(1, 2, 3),
            pad=2.4,
        )
    )

    # 09 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "09",
        "Weight and endurance",
        f"The repo model rerun with {code('decisions_2026-12-20.csv')}: the October 18 "
        "scenario with the E616P frame and structure rows replaced by this ledger.",
    )
    st += img(
        "chart_model",
        CW,
        "Figure 7. Conservative profile: 150 W non-propulsion, 70% usable energy, +10% margin, +0.65 kg. "
        "Dashed lines are the R5 20-minute target and the Part 107 limit (55 lb). Bars are predictions, not R5 evidence.",
    )
    mt = [
        ["Battery", "Takeoff (E616P / 1700)", "Hover power", "Hover current", "Pred. min", "Pred. ≥20"]
    ]
    for bid, res in n["new_c"].items():
        o = n["old_c"][bid]
        if res.minutes is None:
            mt.append(
                [
                    res.battery.name,
                    f"{o.takeoff_kg / LB:.1f} / {res.takeoff_kg / LB:.1f} lb",
                    "outside bench table",
                    "-",
                    "-",
                    "-",
                ]
            )
            continue
        mt.append(
            [
                res.battery.name,
                f"{o.takeoff_kg / LB:.1f} / {res.takeoff_kg / LB:.1f} lb",
                f"{o.total_w / 1000:.2f} / {res.total_w / 1000:.2f} kW",
                f"{o.hover_current_a:.0f} / {res.hover_current_a:.0f} A",
                f"{o.minutes:.1f} / {res.minutes:.1f}",
                f"{'Yes' if o.minutes >= 20 else 'No'} / {'Yes' if res.minutes >= 20 else 'No'}",
            ]
        )
    st.append(
        table(mt, [1.9 * inch, 1.45 * inch, 1.15 * inch, 1.0 * inch, 0.85 * inch, 0.75 * inch])
    )
    st.append(Spacer(1, 4))
    st.append(
        P(
            "“Outside bench table”: the lighter aircraft is below the table's lowest point (3.535 kg per motor) and the "
            "model refuses to extrapolate. Batteries from coyote/model/batteries.csv. Full output in Appendix C.",
            "small",
        )
    )
    st += B(
        [
            f"<b>Margin is the headline.</b> With a Neo 33Ah the aircraft goes from {margin_old:.1f} lb to {margin_new:.1f} lb under 55 lb.",
            f"<b>Predicted hover clears 20 min</b> on the 33Ah and 36Ah packs; the 26Ah pack just clears at {n['new_c']['tattu_neo_26ah'].minutes:.1f} min. Not R5 evidence: R5 needs logged useful flight with a 25% reserve.",
            f"<b>R10 gets easier:</b> about {r10:.0f} A continuous instead of about 130 A.",
            "<b>Still a screening model</b>: hover only, original X8 curve, catalog masses.",
        ]
    )

    # 10 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "10",
        "Bill of materials",
        f"Generated from {code('coyote/frame/parts.csv')}. Unit prices from listings checked "
        "December 20, 2026, or marked as estimates.",
    )
    bom = [["#", "Part", "Spec", "Buy", "Unit", "Likely", "Sources", "Basis"]]
    k = 0
    for p in n["parts"]:
        if p.qty_buy == 0:
            continue
        k += 1
        unit = (
            f"${p.price_likely_usd:,.2f}"
            if p.price_low_usd == p.price_high_usd
            else f"${p.price_low_usd:,.0f}–{p.price_high_usd:,.0f}"
        )
        bom.append(
            [
                str(k),
                p.part,
                p.spec,
                str(p.qty_buy),
                unit,
                f"${p.cost_usd('likely'):,.0f}",
                ", ".join(p.sources.split()),
                p.price_basis,
            ]
        )
    bom.append(["", "<b>Subtotal</b>", "", "", "", f"<b>${n['subtotal']:,.0f}</b>", "", ""])
    bom.append(
        [
            "",
            f"Contingency, {CONTINGENCY:.0%}",
            "",
            "",
            "",
            f"${n['subtotal'] * CONTINGENCY:,.0f}",
            "",
            "",
        ]
    )
    bom.append(
        [
            "",
            "<b>Total, likely</b>",
            f"Range ${cost['low']:,.0f}–${cost['high']:,.0f}",
            "",
            "",
            f"<b>${cost['likely']:,.0f}</b>",
            "",
            "",
        ]
    )
    st.append(
        table(
            bom,
            [
                0.25 * inch,
                1.0 * inch,
                2.2 * inch,
                0.35 * inch,
                0.75 * inch,
                0.55 * inch,
                0.95 * inch,
                0.75 * inch,
            ],
            align_right=(5,),
            pad=2.2,
        )
    )
    st.append(
        P(
            "Includes one spare arm tube and one spare fold joint. Excludes the six X8 G2 units, props, battery, charger, "
            "sensors, avionics and power harness.",
            "small",
        )
    )

    # 11 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1("11", "Cost", "Where the money goes, and where the uncertainty is.")
    st += img(
        "chart_cost",
        CW,
        "Figure 8. Cost by group before contingency. Dots are the likely value; bars span low to high.",
    )
    st += B(
        [
            "<b>Carbon plates are the big unknown.</b> SendCutSend prices from the uploaded DXF, so the range collapses to one "
            "number as soon as the CAD exists.",
            "<b>Fold joints are now a known price.</b> RJX3763 is in stock at $55.99 [S13]; RJX3156 at $51.99 is the fallback [S14]. "
            "Both are heavier (243–248 g) than Rev A assumed (190 g); the mass and model already include that.",
            "<b>Jigs, labels and the torque screwdriver</b> are new in Rev B: about $250 that buys a mistake-proof build.",
        ]
    )

    # 12 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "12",
        "Buy now: measurement parts",
        "Approved December 20, 2026 as a hold exception. Two parts, about $110 plus "
        "shipping. Nothing else is ordered until these are measured.",
    )
    src = n["sources"]
    st.append(
        table(
            [
                ["Part", "Price", "Link", "Why"],
                [
                    "RJX3763 40 mm folding arm connector, self-locking (1 pc)",
                    "$55.99",
                    link(src["S13"]["url"]),
                    "Bolt pattern, socket depth, pivot position and body height set the plate CAD",
                ],
                [
                    "WHABEST 3K carbon tube, 40 × 36 × 1000 mm (1 pc)",
                    "about $52.49",
                    link(src["S16"]["url"]),
                    "Real OD/ID and wall for the clamp fit; becomes arm 1 or the spare",
                ],
            ],
            [2.0 * inch, 0.75 * inch, 2.75 * inch, 1.6 * inch],
        )
    )
    st.append(Spacer(1, 6))
    st.append(
        P(
            f"Alternatives if either sells out: RJX3156 [S14]; the Amazon WHABEST listing [S17] ({src['S17']['url']}).",
            "small",
        )
    )
    st.append(P("When they arrive", "h2"))
    st += B(
        [
            "Weigh both on a kitchen scale.",
            "Photograph the joint from the top, side and bottom next to a ruler, and the tube end with calipers across it.",
            "Measure: bolt hole spacing (both directions), hole size, socket depth, body height, and the tube's outside and inside diameter.",
            "Send the photos and numbers to Claude. Claude then does the CAD, the jigs and Rev B of the assembly guide.",
        ]
    )
    st.append(Spacer(1, 6))
    st.append(
        note(
            "<b>Motors later:</b> the X8 G2 is sold as CW and CCW combo kits. When the time comes, buy three of each "
            "[S31]. Mount per the CW/CCW mark on the motor."
        )
    )

    # 13 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "13",
        "Mistake-proof assembly",
        "The frame is designed so a wrong assembly won't fit, or looks wrong right away. "
        f"The full step-by-step guide is {code('coyote/frame/ASSEMBLY.md')} and a printable PDF.",
    )
    st.append(
        table(
            [["Code", "Feature", "Stops this mistake"]]
            + [[f.code, f.what, f.prevents] for f in AC.FEATURES],
            [0.5 * inch, 4.0 * inch, 2.6 * inch],
            pad=2.6,
        )
    )
    st.append(Spacer(1, 6))
    st.append(P("PX4 motor map (Hexarotor x, airframe 6001)", "h2"))
    st.append(
        table(
            [["Motor", "Position", "Spins", "Tape"]]
            + [[f"M{m.number}", m.position, m.direction, m.tape] for m in MOTORS],
            [0.8 * inch, 2.4 * inch, 1.0 * inch, 1.0 * inch],
        )
    )
    st.append(
        P(
            "From PX4's 6001_hexa_x parameters [S29, S30]: KM −0.05 marks the CW rotors. QGroundControl's Actuators "
            "picture is the final check (assembly step 12).",
            "small",
        )
    )

    # 14 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1("14", "Tests and schedule", "Who does what, and the tests that gate each step.")
    st.append(
        table(
            [
                ["Test", "How", "Pass"],
                [
                    "T1 Fit-check",
                    "Plywood plates, real joint, tube offcut, printed dummies. Rotate each gimbal dummy through full yaw.",
                    "All sweeps clear by ≥10 mm; sled moves ±60 mm",
                ],
                [
                    "T2 Arm proof",
                    "Joint between plate offcuts; hang 26.25 kg at the motor axis for 2 min; dial indicator at the tip.",
                    f"Deflection near {proof.deflection_mm:.0f} mm; permanent set <0.5 mm; no slip",
                ],
                ["T3 Twist", "10 N·m at the motor clamp.", "No rotation at witness marks"],
                [
                    "T4 Tap test",
                    "Clamp the arm, phone or IMU at the tip, tap, read the FFT peak.",
                    f"Peak {n['mode_lo']:.0f}–{n['mode_hi']:.0f} Hz expected",
                ],
                ["T5 Weigh-in", "Every part, then the frame.", "Within 10% of section 08"],
                ["T6 CG", "String-hang test (assembly step 11).", "Within 10 mm after sled trim"],
                [
                    "T7 Motor map",
                    "QGC Actuators test, props off (assembly step 12).",
                    "Right arm, right direction, all six",
                ],
                [
                    "T8 Vibration",
                    "Tethered hover; PX4 accel FFT; images checked for jello.",
                    "No dominant peak at the arm mode",
                ],
            ],
            [0.95 * inch, 4.1 * inch, 2.05 * inch],
        )
    )
    st.append(Spacer(1, 8))
    st += img(
        "chart_gantt",
        CW,
        "Figure 9. Weeks from the measurement-part order. X500 goes first under R8.",
    )
    st.append(
        note(
            "<b>Carbon dust:</b> cut wet or under a shop vacuum, wear a P100 or N95 mask, gloves and glasses, clean with "
            "a damp cloth. It irritates skin and lungs and conducts electricity."
        )
    )

    # 15 -----------------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1("15", "Risks", "Ranked by how likely they are to cost time or money.")
    st.append(
        table(
            [
                ["Risk", "Impact", "Mitigation"],
                [
                    "Fold-joint quality: imported castings, no published load rating",
                    "Arm play or failure",
                    "Measure one first; proof-test every joint (T2); spare joint",
                ],
                [
                    "Carbon plate cost",
                    "+$500 or more",
                    "Instant quote from DXF before committing; nest parts",
                ],
                [
                    f"Arm mode below once-per-rev ({n['mode']:.0f} vs {n['rotor_hz']:.0f} Hz)",
                    "Vibration, image jello",
                    "Tap test; PX4 logs; notch filter; damping per gimbal",
                ],
                [
                    "Gimbal fit: 85 mm balance on Pixy LR; ZT30 height figures differ",
                    "Cross-plate rework",
                    "Fit-check with dummies; slotted holes",
                ],
                [
                    "Weight creep",
                    "Lose the 55 lb margin",
                    f"Weigh everything; {margin_new:.1f} lb of margin is the buffer",
                ],
                [
                    "Assembly error (motor order, CW/CCW, plate orientation)",
                    "Crash on first spool-up",
                    "Keyed parts, color codes, bags, photo checks, QGC test (section 13)",
                ],
                [
                    "LiDAR occlusion by legs and gimbals",
                    "Gaps in the point cloud",
                    "Bench occlusion scan; mask in software",
                ],
                [
                    "Marsh operations: soft ground, salt, spray",
                    "Tip-over, corrosion",
                    "600 mm track; canopy later; X8 G2 is IPX6 [S1], avionics aren't",
                ],
                [
                    "Material assumptions",
                    "Real safety factors lower",
                    "Proof test (T2) is the gate, not the calculation",
                ],
            ],
            [2.55 * inch, 1.45 * inch, 3.1 * inch],
        )
    )

    # Appendices --------------------------------------------------------------------------------
    st.append(PageBreak())
    st += h1(
        "A",
        "Sources",
        f"From {code('coyote/frame/sources.csv')}. Checked December 20, 2026; no vendor contacted.",
    )
    srows = [["#", "What was used", "Where"]]
    for sid, r in n["sources"].items():
        srows.append(
            [
                sid,
                f'<font size="7.2">{r["used_for"]}</font>',
                f'<font size="6.2">{link(r["url"])}</font>',
            ]
        )
    st.append(table(srows, [0.38 * inch, 3.0 * inch, 3.72 * inch], pad=1.9))
    st.append(PageBreak())
    st += h1("B", "Assumptions and limits")
    st += B(
        [
            "Arm tube 40×36 mm, density 1.55 g/cm³, E = 55 GPa, 300 MPa allowable: conservative placeholders until vendor data or T2.",
            f"Arm lever {DEFAULT.lever_mm:.0f} mm from pivot ({DEFAULT.pivot_radius_mm:.0f} mm radius) to motor axis. Cut length about "
            f"{DEFAULT.tube_len_mm:.0f} mm until the joint is measured.",
            "Motor unit at the tip about 0.95 kg for the vibration estimate.",
            "Hover rotor speed scaled from the original X8 table; the X8 G2 table hasn't been transcribed.",
            "Joint mass 248 g each (RJX3763 listing).",
            "Plate prices estimated from SendCutSend's published examples; not a quote.",
            "Gimbal yaw sweep radius = half the footprint diagonal.",
            "Endurance from the repo model: hover only, no climb, cruise, gusts, temperature or voltage sag.",
            f"Landing case: 2.5 g on four legs, 20° splay, friction 0.5, {n33.takeoff_kg:.1f} kg aircraft.",
            "Nothing here was confirmed with a vendor or a physical part.",
        ]
    )
    st.append(Spacer(1, 6))
    st += h1(
        "C",
        "Model output",
        f"{code('python -m coyote.model.endurance --changes coyote/model/decisions_2026-12-20.csv')}",
    )
    for profile, res in (("conservative", n["new_c"]), ("screening", n["new_s"])):
        data = [["Battery", "Takeoff", "<55 lb", "Hover W", "Current", "Minutes"]]
        for r in res.values():
            data.append(
                [
                    r.battery.name,
                    f"{r.takeoff_kg:.3f} kg ({r.takeoff_kg / LB:.1f} lb)",
                    "yes" if r.under_55_lb else "NO",
                    "outside table" if r.total_w is None else f"{r.total_w:,.0f}",
                    "-" if r.hover_current_a is None else f"{r.hover_current_a:.0f} A",
                    "-" if r.minutes is None else f"{r.minutes:.1f}",
                ]
            )
        st.append(
            KeepTogether(
                [
                    P(f"Profile: {profile}", "h3"),
                    table(
                        data,
                        [2.2 * inch, 1.6 * inch, 0.6 * inch, 1.0 * inch, 0.8 * inch, 0.9 * inch],
                    ),
                    Spacer(1, 6),
                ]
            )
        )
    st += h1("D", "What changed since Rev A")
    st += B(
        [
            "Owner decisions recorded: frame adopted, JT128 Option B, folding arms, measurement parts, mistake-proof assembly.",
            "Fold joint: RJXHobby $41.99 (sold out) → RJX3763 $55.99, 248 g (was 190 g assumed).",
            "Arm tube source: RJX 1000 mm tubes (sold out) → WHABEST 40×36×1000 mm on eBay.",
            f"Frame mass 5.567 → {n['frame']:.3f} kg; likely cost $2,878 → ${cost['likely']:,.0f}.",
            "Added: motor numbers and CW/CCW on the drawings, keyed plates, jigs, labeling kit, torque screwdriver, assembly guide.",
            "Model now runs from the repo's own batteries.csv (the semi-solid 33Ah row from Rev A was dropped).",
            f"Everything in this PDF is generated by {code('python -m coyote.frame.docs_src.build')}.",
        ]
    )
    return st


def build_pdf() -> str:
    n = numbers()
    DOCS_DIR.mkdir(exist_ok=True)
    path = DOCS_DIR / PDF_NAME
    doc = BaseDocTemplate(
        str(path),
        pagesize=letter,
        leftMargin=M,
        rightMargin=M,
        topMargin=0.75 * inch,
        bottomMargin=0.7 * inch,
        title=f"Coyote-1700 Airframe Proposal, {REV}",
        author="Claude for Travis",
        subject="Custom hexacopter frame for the Coyote research platform",
    )
    body = header_footer(
        "COYOTE-1700  ·  AIRFRAME PROPOSAL",
        f"{REV.upper()}  ·  {DATE}",
        "Frame only. Screening estimates from published specs, not weighed parts or flight qualification.",
    )
    doc.addPageTemplates(
        [
            PageTemplate("cover", [Frame(0, 0, W, H, id="c")], onPage=_cover(n)),
            PageTemplate(
                "body",
                [
                    Frame(
                        M,
                        0.7 * inch,
                        CW,
                        H - 1.45 * inch,
                        id="b",
                        leftPadding=0,
                        rightPadding=0,
                        topPadding=0,
                        bottomPadding=0,
                    )
                ],
                onPage=body,
            ),
        ]
    )
    doc.build(story(n))
    return str(path)
