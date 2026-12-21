"""Single source for the Coyote-1700 assembly guide (Markdown and PDF are both generated from this).

Edit the text here, then run ``python -m coyote.frame.docs_src.build``.
Markup: <b>bold</b> is the only inline tag; the renderers convert it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from coyote.frame.design import MOTORS

TITLE = "Coyote-1700 Assembly Guide"
REV = "Rev A"
DATE = "2026-12-20"
STATUS = (
    "Rev A is written from published dimensions. Screw lengths, the fold direction and the jig files are "
    "set after the measurement joint and tube arrive; those places say <b>TBD after measuring</b>. "
    "Rev B of this guide fills them in. Do not cut carbon until Rev B."
)

GOLDEN_RULES = [
    "<b>Props OFF, always.</b> Battery unplugged for every step except step 12 (motor test, still props OFF). "
    "Props go on at the field, last.",
    "<b>One step, one bag.</b> Open only that step's bag. Parts left over at the end of a step mean STOP.",
    "<b>Never force anything.</b> If a part needs force, it is the wrong part or it is the wrong way round. STOP.",
    "<b>Two screw sizes only.</b> M4 holds the structure (plates, standoffs, joints). M3 holds everything else.",
    "<b>Torque screwdriver on every screw.</b> M4 = 2.2 N·m. M3 = 1.0 N·m. Never by feel.",
    "<b>No glue, no epoxy, anywhere.</b> Blue threadlocker only where metal screws into metal.",
    "<b>Photo box = photo.</b> Where a step says Photo for Claude, send it and wait for an OK before the next step.",
]

STOP_RULE = (
    "STOP means: put the tools down, take a photo, send it to Claude, and do not undo or redo anything until "
    "you hear back. A STOP is cheap. A wrong hole in carbon is not."
)


@dataclass(frozen=True)
class Feature:
    code: str
    what: str
    prevents: str


FEATURES = [
    Feature(
        "P1",
        "Top plate has 1 notch on its front edge, bottom plate has 2. Both have a FWD arrow cut through.",
        "Swapping the plates or mounting one backwards",
    ),
    Feature(
        "P2",
        "One standoff hole on each plate is moved 6° (orange in the drawings).",
        "Rotating a plate 60° or flipping it: the holes only line up one way",
    ),
    Feature(
        "P3",
        "Beside each joint pad, a row of small notches. Count = motor number (1 to 6).",
        "Putting an arm on the wrong pad",
    ),
    Feature(
        "P4",
        "Each arm gets a number label and a color band: green = CW motor, blue = CCW motor.",
        "Mixing CW and CCW motors",
    ),
    Feature(
        "P5",
        "Hardware comes in one numbered bag per step, with counts written on the bag.",
        "Wrong screw in the wrong place; a left-over part is an instant alarm",
    ),
    Feature(
        "P6",
        "Only M4 and M3 screws exist on this frame; the torque screwdriver has two settings.",
        "Over- or under-tightening, stripped threads, crushed carbon",
    ),
    Feature(
        "P7",
        "Paint-pen witness line across every clamp and latch after torquing.",
        "Not noticing a screw or arm that has turned",
    ),
    Feature(
        "P8",
        "Printed jigs: cut guide, depth gauge, rivet drill jig, motor level gauge, 600 mm skid spacer.",
        "Measuring by eye; holes and cuts in the wrong place",
    ),
    Feature(
        "P9",
        "A plywood or ABS copy of every plate is assembled first (fit-check).",
        "Finding a mistake after paying for carbon",
    ),
    Feature("P10", "No glue anywhere.", "A mistake that cannot be taken apart"),
    Feature(
        "P11", "Photo checkpoints reviewed by Claude.", "Carrying an early mistake into later steps"
    ),
    Feature(
        "P12",
        "Front cross-plate is marked P (port, Pixy LR) and S (starboard, ZT30); hole patterns differ.",
        "Swapping the two gimbals",
    ),
    Feature(
        "P13",
        "Tick marks every 20 mm on the battery sled slots; the right tick is written on each pack.",
        "Guessing the CG position each flight",
    ),
    Feature("P14", "Legs labeled FL, FR, RL, RR on tape at the top clamp.", "Mixing legs or tees"),
    Feature(
        "P15",
        "Motor signal cables labeled at both ends with the motor number.",
        "Plugging a motor into the wrong autopilot output",
    ),
    Feature(
        "P16", "Laminated pre-flight card zip-tied to the frame.", "Skipping a check at the field"
    ),
]

TOOLS = [
    "Torque screwdriver, 1.0 to 2.5 N·m, with 2.5 mm and 3 mm hex bits (in the parts list)",
    "Hex keys 2.5 mm and 3 mm, and an 8 mm / 7 mm nut driver for nylock nuts",
    "Paint pen (white or yellow), green and blue electrical tape, number labels, fine marker",
    "Steel ruler or tape measure, digital calipers, small bubble level",
    "Kitchen or shipping scale (0.1 g for small parts, 50 kg hanging scale for the frame)",
    "For tube cutting only: fine abrasive or diamond blade, shop vacuum, N95/P100 mask, gloves, glasses",
    "String, a hook in a beam or a door frame, and a weight on a thread (plumb line) for the CG check",
    "Phone for photos; a laptop with QGroundControl for the motor test",
]


@dataclass(frozen=True)
class Step:
    number: int
    title: str
    goal: str
    bag: str
    minutes: str
    figure: str | None
    caption: str
    do: list[str]
    check: list[str]
    stop_if: list[str]
    photo: str | None = None
    note: str | None = None
    extra: list[list[str]] = field(default_factory=list)


def _motor_table() -> list[list[str]]:
    rows = [
        ["Motor", "Where (from above, nose up)", "Spins", "Tape", "Plugs into autopilot output"]
    ]
    for m in MOTORS:
        rows.append([f"M{m.number}", m.position, m.direction, m.tape, f"MAIN {m.number}"])
    return rows


STEPS = [
    Step(
        0,
        "Unpack, count and bag",
        "Every part is counted, weighed and in its numbered bag before any building starts.",
        "Everything",
        "60-90",
        None,
        "",
        [
            "Clear a table at least 1.2 m long. Lay a towel on it so carbon edges don't get scratched.",
            "Open each box one at a time. Check every part against the parts list (<b>coyote/frame/parts.csv</b>).",
            "Weigh each part type once and write the weight on the box. Send the list to Claude.",
            "Sort the screws into bags 1 to 13 using the bag list below. Write the step number and the count on each bag.",
            "Put the spares (1 arm tube, 1 fold joint, 2 standoffs, extra screws) in a bag marked SPARES. Do not use them yet.",
        ],
        [
            "Every row of the parts list is ticked.",
            "13 numbered bags plus SPARES.",
            "Weights sent to Claude.",
        ],
        ["A part is missing, cracked, or more than 10% heavier than the parts list says."],
        "All bags laid out in a row, labels readable.",
    ),
    Step(
        1,
        "Prepare the six arm tubes",
        "Six tubes cut to the same length, labeled with their motor number and color, depth line marked.",
        "Bag 1 (labels, tape) + 6 tubes + cut guide jig + depth gauge",
        "90",
        "asm_tube",
        "One finished arm tube. Only one hole is ever drilled, at the motor end, in step 7.",
        [
            "Wear the mask, gloves and glasses. Keep the shop vacuum nozzle at the blade.",
            "Slide a tube into the printed <b>cut guide</b> until it hits the stop. Cut through the slot. "
            "Length: <b>TBD after measuring</b> (about 620 mm).",
            "Sand the cut end lightly and wipe the dust off with a damp cloth.",
            "Repeat for all six. Stand them side by side on the table: the ends must line up within 1 mm.",
            "Put the <b>depth gauge</b> on the root end and draw the black depth line around the tube.",
            "Label each tube with its number 1 to 6, just outboard of the depth line.",
            "Wrap the color band near the motor end: <b>green on 1, 3, 6</b> (CW). <b>Blue on 2, 4, 5</b> (CCW).",
        ],
        [
            "Six tubes, same length within 1 mm.",
            "Three green (1, 3, 6), three blue (2, 4, 5).",
            "No holes anywhere yet.",
        ],
        [
            "A tube is cracked, frayed or crushed at either end.",
            "You are tempted to drill a hole at the root end. Never.",
        ],
        "All six tubes side by side, labels and color bands up.",
        note="Carbon dust is an irritant and conducts electricity. Clean the table before touching electronics.",
    ),
    Step(
        2,
        "Bottom plate and standoffs",
        "The bottom plate is on the table the right way up, with 12 standoffs standing on it.",
        "Bag 2: 12 standoffs M4 × 60, 12 screws M4 × 10, 12 washers M4",
        "30",
        "plate_bottom",
        "Bottom plate seen from above. Two notches on the front edge, FWD arrow pointing away from you.",
        [
            "Find the plate with <b>2 notches</b>. That is the bottom plate.",
            "Lay it on the table with the FWD arrow pointing <b>away</b> from you and the 2 notches on the far edge.",
            "Find the one standoff hole that is not evenly spaced (the offset hole). It is at the back left.",
            "From underneath: screw + washer up through the plate into a standoff. 2.2 N·m.",
            "Do all 12. Draw a witness line from each screw head onto the plate.",
        ],
        [
            "2 notches at the front, FWD arrow away from you.",
            "12 standoffs, all straight up, none wobble.",
            "Bag 2 is empty.",
        ],
        ["A standoff will only go in at an angle. The plate is upside down: turn it over."],
        "Plate with 12 standoffs, from above, FWD arrow visible.",
    ),
    Step(
        3,
        "Fold joints onto the bottom plate",
        "Six fold-joint bases sit on the six pads, each one on the pad whose notch count matches its number.",
        "Bag 3: 6 fold joints, 24 screws M4 (length TBD after measuring), 24 washers, 24 nylock nuts if the joint has plain holes",
        "45",
        "asm_joints",
        "Pad numbers from above. Count the small notches next to each pad: 1 notch = motor 1, and so on.",
        [
            "Put a number label 1 to 6 on each joint.",
            "Count the notches beside a pad. Put the joint with that number on that pad.",
            "Line up the fold arrow on the joint with the fold arrow engraved by the pad "
            "(fold direction <b>TBD after measuring</b>).",
            "4 screws with washers per joint. Tighten in an X pattern to 2.2 N·m.",
            "Witness line on every screw.",
        ],
        [
            "Joint numbers match notch counts on all six pads.",
            "All six fold arrows match the engraved arrows.",
            "Each joint opens and closes by hand and latches with a click.",
        ],
        [
            "A joint has side play when latched.",
            "A joint will not latch, or the latch needs a tool to close.",
        ],
        "Plate with all six joints, numbers readable.",
    ),
    Step(
        4,
        "Avionics tray",
        "The avionics tray floats on four dampers in the middle of the bottom plate, arrow forward.",
        "Bag 4: avionics tray, 4 dampers, 4 screws M3 (length TBD), 4 washers M3",
        "20",
        "asm_stack",
        "Side view of the center stack. The tray sits between the plates on four dampers.",
        [
            "Press the four dampers into the tray corners.",
            "Set the tray on the four blue-marked holes in the bottom plate, with its arrow pointing FWD.",
            "Screw through each damper. 1.0 N·m. The damper should bulge only a little.",
        ],
        [
            "Tray arrow matches the plate FWD arrow.",
            "Tray wiggles slightly on the dampers and does not touch any standoff.",
        ],
        ["A damper is torn, or the tray touches a standoff or joint."],
        None,
    ),
    Step(
        5,
        "Top plate",
        "The top plate closes the sandwich, the same way round as the bottom plate.",
        "Bag 5: top plate, 12 screws M4 × 10, 12 washers M4, 24 screws M4 for the joints (length TBD)",
        "30",
        "plate",
        "Top plate from above: 1 notch at the front, FWD arrow, battery slots, GNSS mast feet.",
        [
            "Find the plate with <b>1 notch</b>. That is the top plate.",
            "FWD arrow pointing the same way as the bottom plate's arrow. Lower it onto the standoffs.",
            "If the holes don't all line up, lift it off and turn it. Do not push.",
            "12 screws into the standoffs, then 4 screws into each joint. All 2.2 N·m, X pattern.",
            "Witness lines.",
        ],
        [
            "Both FWD arrows point the same way, both notches at the front.",
            "Every joint still folds and latches by hand.",
        ],
        ["The holes only line up with a lever or a hammer. Something is upside down."],
        "Center body from above and from the side.",
    ),
    Step(
        6,
        "Arms into the joints",
        "Each numbered arm is in the joint with the same number, pushed in to its depth line.",
        "Bag 6: 6 prepared arm tubes; joint clamp screws are already in the joints",
        "40",
        "asm_arms",
        "Arm numbers and colors from above. Green arms carry CW motors, blue arms carry CCW motors.",
        [
            "Take arm 1. Find joint 1 (one notch). Open the joint clamp.",
            "Slide the arm in until the black depth line touches the joint. Color band at the outer end.",
            "Turn the arm so its label is on top.",
            "Tighten the joint's clamp screws to 2.2 N·m. Witness line across clamp and tube.",
            "Repeat for arms 2 to 6.",
        ],
        [
            "Arm number = joint number = notch count, all six.",
            "Looking down, clockwise from the right arm: green 1, blue 4, green 6, blue 2, green 3, blue 5.",
            "No arm turns when you twist it hard by hand.",
        ],
        ["An arm slides in past its depth line, or will not reach it."],
        "Whole frame from above with all arm labels visible.",
    ),
    Step(
        7,
        "Motors (X8 G2 D40)",
        "CW motors on green arms, CCW motors on blue arms, all level, each with its rivet.",
        "Bag 7: 3 X8 G2 CW + 3 X8 G2 CCW, Hobbywing's own fasteners, rivet drill jig, level gauge, cable labels",
        "120",
        "asm_motors",
        "Prop rotation seen from above. You will confirm it in QGroundControl in step 12, props off.",
        [
            "Read the CW or CCW mark on each motor. Put the 3 CW motors next to the green arms (1, 3, 6).",
            "Slide a motor onto its arm per Hobbywing's manual. Do not drill yet.",
            "Put the <b>level gauge</b> on the motor top and turn the motor until the bubble is centered.",
            "Clamp the <b>rivet drill jig</b> to the tube against the motor. Drill the one 4.2 mm hole through the jig.",
            "Fit the rivet or pin as Hobbywing's manual shows. Tighten the motor clamp screws to Hobbywing's value.",
            "Label the signal cable at both ends: M1, M2 ... matching the arm.",
            "Witness lines on every motor clamp.",
        ],
        [
            "Green arm = CW motor, blue arm = CCW motor, all six.",
            "All six motor tops level (bubble centered).",
            "Each signal cable labeled at both ends.",
        ],
        [
            "A CW motor ended up on a blue arm, or the other way round.",
            "The drill wanders or the jig moves. Stop drilling immediately.",
        ],
        "Each motor close up, showing the CW/CCW mark and the arm color in one picture.",
        extra=_motor_table(),
    ),
    Step(
        8,
        "Landing gear",
        "Four legs, four tees and two skids, square and level, skids 600 mm apart.",
        "Bag 8: 4 legs, 4 top clamps, 4 tees, 2 skids, 8 screws M3 + nuts for the clamps, tee screws (supplied)",
        "45",
        "asm_gear",
        "Front view. Front-left (FL) is on the aircraft's left, which is on YOUR right when you face the nose.",
        [
            "Label the legs FL, FR, RL, RR with tape at the top.",
            "Bolt the four top clamps to the marked holes under the bottom plate. 1.0 N·m.",
            "Push each leg into its clamp to the line, then fit a tee on the bottom of each leg.",
            "Slide a skid through the two left tees and one through the two right tees.",
            "Put the <b>600 mm skid spacer</b> between the skids at the front, then at the rear. Tighten the tees.",
            "Witness lines on all clamps and tees.",
        ],
        [
            "Skids 600 mm apart at the front and at the rear (within 2 mm).",
            "Frame sits level on a flat floor (bubble on the top plate).",
        ],
        ["The frame rocks on a flat floor."],
        "Frame standing on the floor, from the front and from the side.",
    ),
    Step(
        9,
        "Payload rails, front and rear plates",
        "Two rails under the body, the gimbal cross-plate at the front and the LiDAR plate at the rear.",
        "Bag 9: 2 rails, 12 rail clamps, 24 screws M3 + nuts, front cross-plate (P/S marked), rear plate",
        "45",
        "asm_deck",
        "The payload deck from above. Blue dashed parts hang under the body.",
        [
            "Bolt 4 rail clamps under the bottom plate at the blue-marked holes. Slide the 2 rails in, centered.",
            "Front cross-plate: P on the left (port), S on the right (starboard), as you sit in the aircraft facing forward.",
            "Clamp it to the front of the rails with 4 clamps. Clamp the rear plate to the back with 4 clamps.",
            "Measure rail to rail at the front and at the back: must be the same within 1 mm.",
            "All M3 at 1.0 N·m. Witness lines.",
        ],
        [
            "P is on the aircraft's left. S is on the aircraft's right.",
            "Rails parallel within 1 mm.",
        ],
        ["The cross-plate holes don't match the clamps. It is the wrong way round; turn it."],
        "Underside of the aircraft, showing P and S.",
    ),
    Step(
        10,
        "Sensors (dummies first)",
        "Every sensor in its place, first as a printed dummy, then the real thing.",
        "Bag 10: printed dummies, Pixy LR damping plate + 8 balls, ZT30 claw, OAK-D bracket, LiDAR bracket, radio standoffs",
        "120",
        "asm_sensors",
        "Side view. Pixy LR on the port side, ZT30 beside it on the starboard side, OAK-D on the front, LiDAR under the rear.",
        [
            "Fit the printed dummies first: Pixy LR + lens, ZT30, OAK-D, JT128.",
            "Turn each gimbal dummy slowly through its full sweep by hand. Watch for anything it touches.",
            "Only when every sweep is clear: swap the dummies for the real sensors, one at a time.",
            "Pixy LR: damping plate with 8 balls on the P side. ZT30: its own quick-release claw on the S side.",
            "OAK-D: bracket on the rail ends, 15° down. LiDAR: inverted under the rear plate (Option B).",
            "Route cables through the round pass-through hole. Leave a loose loop at each gimbal.",
        ],
        [
            "Both gimbals sweep fully with at least 10 mm to spare everywhere.",
            "No cable is tight at any gimbal angle.",
        ],
        ["Anything touches during a sweep. Do not fit the real sensor."],
        "Each gimbal at its left and right sweep limit.",
    ),
    Step(
        11,
        "Battery sled and balance (CG)",
        "The aircraft hangs level with the battery in place; the right tick mark is written on the pack.",
        "Bag 11: battery sled, 2 rails, 2 straps, rubber pad; string and plumb line",
        "45",
        "asm_cg",
        "String-hang test. The plumb line from the hang point must cross the center mark on the plate.",
        [
            "Fit the sled in the top plate slots. Strap the battery on (no plugs connected).",
            "Tie strings to two opposite motor mounts (M1 and M2). Hang the aircraft from the middle.",
            "Look at the bubble level on the top plate. Hang the plumb line from the same hook.",
            "If it hangs nose down, slide the sled back one tick. Nose up, slide forward. Repeat.",
            "Do the same with M3 and M4, then M5 and M6.",
            "Write the tick number on the battery with a marker.",
        ],
        [
            "Bubble centered on all three string pairs; plumb line within 10 mm of the center mark.",
            "Tick number written on the pack.",
        ],
        ["You need more than 3 ticks (60 mm) either way. Send Claude a photo."],
        "Hanging aircraft with the plumb line visible.",
    ),
    Step(
        12,
        "Motor order and direction check (props OFF)",
        "Each motor number spins on the right arm and in the right direction, confirmed in QGroundControl.",
        "Bag 12: none. Laptop with QGroundControl, small strip of tape on each motor bell",
        "30",
        "asm_motors",
        "This is what QGroundControl must show for Hexarotor X. If QGC's own picture differs, QGC wins: STOP.",
        [
            "Props must be OFF. Check twice.",
            "Plug each motor signal cable into the autopilot output with the same number (M1 into MAIN 1, and so on).",
            "In QGroundControl: Vehicle Setup → Airframe → Hexarotor x (airframe 6001). Reboot.",
            "Vehicle Setup → Actuators: outputs MAIN 1 to MAIN 6 set to Motor 1 to Motor 6 (or the board's equivalent).",
            "Plug the battery in now. Props still OFF.",
            "Vehicle Setup → Actuators. Enable the motor test slider. Spin <b>Motor 1</b> at the lowest setting.",
            "Look: the motor that spins must be the <b>right arm</b>, and the tape on its bell must turn the way "
            "the arrow in the picture shows.",
            "Repeat for motors 2 to 6.",
        ],
        [
            "All six spin on the correct arm.",
            "All six spin in the direction shown.",
        ],
        [
            "The wrong motor spins: swap signal cables, never relabel the arms.",
            "A motor spins backwards: the motor is the wrong kit (CW vs CCW) or wired wrong. Send Claude a video.",
        ],
        "Short video of each motor spinning, with the arm label in view.",
    ),
    Step(
        13,
        "Weigh, re-torque, fold test",
        "The frame is weighed, every screw re-checked after a day, and the arms fold and lock cleanly.",
        "Bag 13: pre-flight card, zip ties",
        "45 + 24 h wait",
        None,
        "",
        [
            "Weigh the complete aircraft without battery, then with. Send both numbers to Claude.",
            "Unplug the battery. Wait 24 hours. Re-check every screw with the torque screwdriver. Re-draw any witness line that moved.",
            "Fold and unfold all six arms three times. Every latch must click.",
            "Zip-tie the pre-flight card to the frame.",
        ],
        [
            "Weights sent; Claude updates the model and the parts list.",
            "No witness line moved after 24 hours.",
            "All six arms fold and latch three times.",
        ],
        [
            "A witness line moved after 24 hours.",
            "Takeoff weight with battery is over 24 kg (53 lb).",
        ],
        "Folded aircraft and unfolded aircraft.",
    ),
]

PREFLIGHT = [
    "Six arms unfolded, six latches clicked, six witness lines aligned",
    "Rock each motor by hand: no play",
    "Skids and tees tight, legs not cracked",
    "Battery on its written tick, both straps tight",
    "Gimbals free, lens caps off, cables loose at every gimbal angle",
    "GNSS masts up and locked",
    "Props on last: CW props on green arms, CCW props on blue arms",
]

INSPECTION = [
    ["When", "What"],
    ["Every flight", "Pre-flight card (above)"],
    [
        "Every 10 flights",
        "Torque check on joint, clamp and motor screws; look for black dust at clamps "
        "(fretting); check damper balls for tears",
    ],
    [
        "After any hard landing",
        "Full inspection; twist every arm by hand; re-measure skid spacing; photo to Claude",
    ],
    ["Every 50 flights", "Fold joints off and inspect the latch and hinge pin for wear"],
]
