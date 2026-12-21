# Coyote-1700 Assembly Guide (Rev A, 2026-12-20)

<!-- Generated from coyote/frame/docs_src/assembly_content.py by `python -m coyote.frame.docs_src.build`. Edit the content file, not this one. -->

> Rev A is written from published dimensions. Screw lengths, the fold direction and the jig files are set after the measurement joint and tube arrive; those places say **TBD after measuring**. Rev B of this guide fills them in. Do not cut carbon until Rev B.

Printable version: [Coyote-1700_Assembly_Guide_RevA.pdf](docs/Coyote-1700_Assembly_Guide_RevA.pdf). Design record: [README.md](README.md).

## Read this first

1. **Props OFF, always.** Battery unplugged for every step except step 12 (motor test, still props OFF). Props go on at the field, last.
2. **One step, one bag.** Open only that step's bag. Parts left over at the end of a step mean STOP.
3. **Never force anything.** If a part needs force, it is the wrong part or it is the wrong way round. STOP.
4. **Two screw sizes only.** M4 holds the structure (plates, standoffs, joints). M3 holds everything else.
5. **Torque screwdriver on every screw.** M4 = 2.2 N·m. M3 = 1.0 N·m. Never by feel.
6. **No glue, no epoxy, anywhere.** Blue threadlocker only where metal screws into metal.
7. **Photo box = photo.** Where a step says Photo for Claude, send it and wait for an OK before the next step.

**STOP means: put the tools down, take a photo, send it to Claude, and do not undo or redo anything until you hear back. A STOP is cheap. A wrong hole in carbon is not.**

## How the parts tell you where they go

| Code | Feature | Stops this mistake |
|---|---|---|
| P1 | Top plate has 1 notch on its front edge, bottom plate has 2. Both have a FWD arrow cut through. | Swapping the plates or mounting one backwards |
| P2 | One standoff hole on each plate is moved 6° (orange in the drawings). | Rotating a plate 60° or flipping it: the holes only line up one way |
| P3 | Beside each joint pad, a row of small notches. Count = motor number (1 to 6). | Putting an arm on the wrong pad |
| P4 | Each arm gets a number label and a color band: green = CW motor, blue = CCW motor. | Mixing CW and CCW motors |
| P5 | Hardware comes in one numbered bag per step, with counts written on the bag. | Wrong screw in the wrong place; a left-over part is an instant alarm |
| P6 | Only M4 and M3 screws exist on this frame; the torque screwdriver has two settings. | Over- or under-tightening, stripped threads, crushed carbon |
| P7 | Paint-pen witness line across every clamp and latch after torquing. | Not noticing a screw or arm that has turned |
| P8 | Printed jigs: cut guide, depth gauge, rivet drill jig, motor level gauge, 600 mm skid spacer. | Measuring by eye; holes and cuts in the wrong place |
| P9 | A plywood or ABS copy of every plate is assembled first (fit-check). | Finding a mistake after paying for carbon |
| P10 | No glue anywhere. | A mistake that cannot be taken apart |
| P11 | Photo checkpoints reviewed by Claude. | Carrying an early mistake into later steps |
| P12 | Front cross-plate is marked P (port, Pixy LR) and S (starboard, ZT30); hole patterns differ. | Swapping the two gimbals |
| P13 | Tick marks every 20 mm on the battery sled slots; the right tick is written on each pack. | Guessing the CG position each flight |
| P14 | Legs labeled FL, FR, RL, RR on tape at the top clamp. | Mixing legs or tees |
| P15 | Motor signal cables labeled at both ends with the motor number. | Plugging a motor into the wrong autopilot output |
| P16 | Laminated pre-flight card zip-tied to the frame. | Skipping a check at the field |

## Tools

- Torque screwdriver, 1.0 to 2.5 N·m, with 2.5 mm and 3 mm hex bits (in the parts list)
- Hex keys 2.5 mm and 3 mm, and an 8 mm / 7 mm nut driver for nylock nuts
- Paint pen (white or yellow), green and blue electrical tape, number labels, fine marker
- Steel ruler or tape measure, digital calipers, small bubble level
- Kitchen or shipping scale (0.1 g for small parts, 50 kg hanging scale for the frame)
- For tube cutting only: fine abrasive or diamond blade, shop vacuum, N95/P100 mask, gloves, glasses
- String, a hook in a beam or a door frame, and a weight on a thread (plumb line) for the CG check
- Phone for photos; a laptop with QGroundControl for the motor test

## Bags

| Bag | Step | Contents |
|---|---|---|
| 1 | Prepare the six arm tubes | Bag 1 (labels, tape) + 6 tubes + cut guide jig + depth gauge |
| 2 | Bottom plate and standoffs | Bag 2: 12 standoffs M4 × 60, 12 screws M4 × 10, 12 washers M4 |
| 3 | Fold joints onto the bottom plate | Bag 3: 6 fold joints, 24 screws M4 (length TBD after measuring), 24 washers, 24 nylock nuts if the joint has plain holes |
| 4 | Avionics tray | Bag 4: avionics tray, 4 dampers, 4 screws M3 (length TBD), 4 washers M3 |
| 5 | Top plate | Bag 5: top plate, 12 screws M4 × 10, 12 washers M4, 24 screws M4 for the joints (length TBD) |
| 6 | Arms into the joints | Bag 6: 6 prepared arm tubes; joint clamp screws are already in the joints |
| 7 | Motors (X8 G2 D40) | Bag 7: 3 X8 G2 CW + 3 X8 G2 CCW, Hobbywing's own fasteners, rivet drill jig, level gauge, cable labels |
| 8 | Landing gear | Bag 8: 4 legs, 4 top clamps, 4 tees, 2 skids, 8 screws M3 + nuts for the clamps, tee screws (supplied) |
| 9 | Payload rails, front and rear plates | Bag 9: 2 rails, 12 rail clamps, 24 screws M3 + nuts, front cross-plate (P/S marked), rear plate |
| 10 | Sensors (dummies first) | Bag 10: printed dummies, Pixy LR damping plate + 8 balls, ZT30 claw, OAK-D bracket, LiDAR bracket, radio standoffs |
| 11 | Battery sled and balance (CG) | Bag 11: battery sled, 2 rails, 2 straps, rubber pad; string and plumb line |
| 12 | Motor order and direction check (props OFF) | Bag 12: none. Laptop with QGroundControl, small strip of tape on each motor bell |
| 13 | Weigh, re-torque, fold test | Bag 13: pre-flight card, zip ties |

## Step 0: Unpack, count and bag

**Goal:** Every part is counted, weighed and in its numbered bag before any building starts.  
**Bag:** Everything  
**Time:** about 60-90 min

**Do**

1. Clear a table at least 1.2 m long. Lay a towel on it so carbon edges don't get scratched.
2. Open each box one at a time. Check every part against the parts list (**coyote/frame/parts.csv**).
3. Weigh each part type once and write the weight on the box. Send the list to Claude.
4. Sort the screws into bags 1 to 13 using the bag list below. Write the step number and the count on each bag.
5. Put the spares (1 arm tube, 1 fold joint, 2 standoffs, extra screws) in a bag marked SPARES. Do not use them yet.

**Check before moving on**

- [ ] Every row of the parts list is ticked.
- [ ] 13 numbered bags plus SPARES.
- [ ] Weights sent to Claude.

**STOP if**

- A part is missing, cracked, or more than 10% heavier than the parts list says.

**Photo for Claude:** All bags laid out in a row, labels readable.

## Step 1: Prepare the six arm tubes

**Goal:** Six tubes cut to the same length, labeled with their motor number and color, depth line marked.  
**Bag:** Bag 1 (labels, tape) + 6 tubes + cut guide jig + depth gauge  
**Time:** about 90 min

![One finished arm tube. Only one hole is ever drilled, at the motor end, in step 7.](figures/asm_tube.svg)

*One finished arm tube. Only one hole is ever drilled, at the motor end, in step 7.*

> Carbon dust is an irritant and conducts electricity. Clean the table before touching electronics.

**Do**

1. Wear the mask, gloves and glasses. Keep the shop vacuum nozzle at the blade.
2. Slide a tube into the printed **cut guide** until it hits the stop. Cut through the slot. Length: **TBD after measuring** (about 620 mm).
3. Sand the cut end lightly and wipe the dust off with a damp cloth.
4. Repeat for all six. Stand them side by side on the table: the ends must line up within 1 mm.
5. Put the **depth gauge** on the root end and draw the black depth line around the tube.
6. Label each tube with its number 1 to 6, just outboard of the depth line.
7. Wrap the color band near the motor end: **green on 1, 3, 6** (CW). **Blue on 2, 4, 5** (CCW).

**Check before moving on**

- [ ] Six tubes, same length within 1 mm.
- [ ] Three green (1, 3, 6), three blue (2, 4, 5).
- [ ] No holes anywhere yet.

**STOP if**

- A tube is cracked, frayed or crushed at either end.
- You are tempted to drill a hole at the root end. Never.

**Photo for Claude:** All six tubes side by side, labels and color bands up.

## Step 2: Bottom plate and standoffs

**Goal:** The bottom plate is on the table the right way up, with 12 standoffs standing on it.  
**Bag:** Bag 2: 12 standoffs M4 × 60, 12 screws M4 × 10, 12 washers M4  
**Time:** about 30 min

![Bottom plate seen from above. Two notches on the front edge, FWD arrow pointing away from you.](figures/plate_bottom.svg)

*Bottom plate seen from above. Two notches on the front edge, FWD arrow pointing away from you.*

**Do**

1. Find the plate with **2 notches**. That is the bottom plate.
2. Lay it on the table with the FWD arrow pointing **away** from you and the 2 notches on the far edge.
3. Find the one standoff hole that is not evenly spaced (the offset hole). It is at the back left.
4. From underneath: screw + washer up through the plate into a standoff. 2.2 N·m.
5. Do all 12. Draw a witness line from each screw head onto the plate.

**Check before moving on**

- [ ] 2 notches at the front, FWD arrow away from you.
- [ ] 12 standoffs, all straight up, none wobble.
- [ ] Bag 2 is empty.

**STOP if**

- A standoff will only go in at an angle. The plate is upside down: turn it over.

**Photo for Claude:** Plate with 12 standoffs, from above, FWD arrow visible.

## Step 3: Fold joints onto the bottom plate

**Goal:** Six fold-joint bases sit on the six pads, each one on the pad whose notch count matches its number.  
**Bag:** Bag 3: 6 fold joints, 24 screws M4 (length TBD after measuring), 24 washers, 24 nylock nuts if the joint has plain holes  
**Time:** about 45 min

![Pad numbers from above. Count the small notches next to each pad: 1 notch = motor 1, and so on.](figures/asm_joints.svg)

*Pad numbers from above. Count the small notches next to each pad: 1 notch = motor 1, and so on.*

**Do**

1. Put a number label 1 to 6 on each joint.
2. Count the notches beside a pad. Put the joint with that number on that pad.
3. Line up the fold arrow on the joint with the fold arrow engraved by the pad (fold direction **TBD after measuring**).
4. 4 screws with washers per joint. Tighten in an X pattern to 2.2 N·m.
5. Witness line on every screw.

**Check before moving on**

- [ ] Joint numbers match notch counts on all six pads.
- [ ] All six fold arrows match the engraved arrows.
- [ ] Each joint opens and closes by hand and latches with a click.

**STOP if**

- A joint has side play when latched.
- A joint will not latch, or the latch needs a tool to close.

**Photo for Claude:** Plate with all six joints, numbers readable.

## Step 4: Avionics tray

**Goal:** The avionics tray floats on four dampers in the middle of the bottom plate, arrow forward.  
**Bag:** Bag 4: avionics tray, 4 dampers, 4 screws M3 (length TBD), 4 washers M3  
**Time:** about 20 min

![Side view of the center stack. The tray sits between the plates on four dampers.](figures/asm_stack.svg)

*Side view of the center stack. The tray sits between the plates on four dampers.*

**Do**

1. Press the four dampers into the tray corners.
2. Set the tray on the four blue-marked holes in the bottom plate, with its arrow pointing FWD.
3. Screw through each damper. 1.0 N·m. The damper should bulge only a little.

**Check before moving on**

- [ ] Tray arrow matches the plate FWD arrow.
- [ ] Tray wiggles slightly on the dampers and does not touch any standoff.

**STOP if**

- A damper is torn, or the tray touches a standoff or joint.

## Step 5: Top plate

**Goal:** The top plate closes the sandwich, the same way round as the bottom plate.  
**Bag:** Bag 5: top plate, 12 screws M4 × 10, 12 washers M4, 24 screws M4 for the joints (length TBD)  
**Time:** about 30 min

![Top plate from above: 1 notch at the front, FWD arrow, battery slots, GNSS mast feet.](figures/plate.svg)

*Top plate from above: 1 notch at the front, FWD arrow, battery slots, GNSS mast feet.*

**Do**

1. Find the plate with **1 notch**. That is the top plate.
2. FWD arrow pointing the same way as the bottom plate's arrow. Lower it onto the standoffs.
3. If the holes don't all line up, lift it off and turn it. Do not push.
4. 12 screws into the standoffs, then 4 screws into each joint. All 2.2 N·m, X pattern.
5. Witness lines.

**Check before moving on**

- [ ] Both FWD arrows point the same way, both notches at the front.
- [ ] Every joint still folds and latches by hand.

**STOP if**

- The holes only line up with a lever or a hammer. Something is upside down.

**Photo for Claude:** Center body from above and from the side.

## Step 6: Arms into the joints

**Goal:** Each numbered arm is in the joint with the same number, pushed in to its depth line.  
**Bag:** Bag 6: 6 prepared arm tubes; joint clamp screws are already in the joints  
**Time:** about 40 min

![Arm numbers and colors from above. Green arms carry CW motors, blue arms carry CCW motors.](figures/asm_arms.svg)

*Arm numbers and colors from above. Green arms carry CW motors, blue arms carry CCW motors.*

**Do**

1. Take arm 1. Find joint 1 (one notch). Open the joint clamp.
2. Slide the arm in until the black depth line touches the joint. Color band at the outer end.
3. Turn the arm so its label is on top.
4. Tighten the joint's clamp screws to 2.2 N·m. Witness line across clamp and tube.
5. Repeat for arms 2 to 6.

**Check before moving on**

- [ ] Arm number = joint number = notch count, all six.
- [ ] Looking down, clockwise from the right arm: green 1, blue 4, green 6, blue 2, green 3, blue 5.
- [ ] No arm turns when you twist it hard by hand.

**STOP if**

- An arm slides in past its depth line, or will not reach it.

**Photo for Claude:** Whole frame from above with all arm labels visible.

## Step 7: Motors (X8 G2 D40)

**Goal:** CW motors on green arms, CCW motors on blue arms, all level, each with its rivet.  
**Bag:** Bag 7: 3 X8 G2 CW + 3 X8 G2 CCW, Hobbywing's own fasteners, rivet drill jig, level gauge, cable labels  
**Time:** about 120 min

![Prop rotation seen from above. You will confirm it in QGroundControl in step 12, props off.](figures/asm_motors.svg)

*Prop rotation seen from above. You will confirm it in QGroundControl in step 12, props off.*

**Do**

1. Read the CW or CCW mark on each motor. Put the 3 CW motors next to the green arms (1, 3, 6).
2. Slide a motor onto its arm per Hobbywing's manual. Do not drill yet.
3. Put the **level gauge** on the motor top and turn the motor until the bubble is centered.
4. Clamp the **rivet drill jig** to the tube against the motor. Drill the one 4.2 mm hole through the jig.
5. Fit the rivet or pin as Hobbywing's manual shows. Tighten the motor clamp screws to Hobbywing's value.
6. Label the signal cable at both ends: M1, M2 ... matching the arm.
7. Witness lines on every motor clamp.

| Motor | Where (from above, nose up) | Spins | Tape | Plugs into autopilot output |
|---|---|---|---|---|
| M1 | right | CW | green | MAIN 1 |
| M2 | left | CCW | blue | MAIN 2 |
| M3 | front-left | CW | green | MAIN 3 |
| M4 | rear-right | CCW | blue | MAIN 4 |
| M5 | front-right | CCW | blue | MAIN 5 |
| M6 | rear-left | CW | green | MAIN 6 |

**Check before moving on**

- [ ] Green arm = CW motor, blue arm = CCW motor, all six.
- [ ] All six motor tops level (bubble centered).
- [ ] Each signal cable labeled at both ends.

**STOP if**

- A CW motor ended up on a blue arm, or the other way round.
- The drill wanders or the jig moves. Stop drilling immediately.

**Photo for Claude:** Each motor close up, showing the CW/CCW mark and the arm color in one picture.

## Step 8: Landing gear

**Goal:** Four legs, four tees and two skids, square and level, skids 600 mm apart.  
**Bag:** Bag 8: 4 legs, 4 top clamps, 4 tees, 2 skids, 8 screws M3 + nuts for the clamps, tee screws (supplied)  
**Time:** about 45 min

![Front view. Front-left (FL) is on the aircraft's left, which is on YOUR right when you face the nose.](figures/asm_gear.svg)

*Front view. Front-left (FL) is on the aircraft's left, which is on YOUR right when you face the nose.*

**Do**

1. Label the legs FL, FR, RL, RR with tape at the top.
2. Bolt the four top clamps to the marked holes under the bottom plate. 1.0 N·m.
3. Push each leg into its clamp to the line, then fit a tee on the bottom of each leg.
4. Slide a skid through the two left tees and one through the two right tees.
5. Put the **600 mm skid spacer** between the skids at the front, then at the rear. Tighten the tees.
6. Witness lines on all clamps and tees.

**Check before moving on**

- [ ] Skids 600 mm apart at the front and at the rear (within 2 mm).
- [ ] Frame sits level on a flat floor (bubble on the top plate).

**STOP if**

- The frame rocks on a flat floor.

**Photo for Claude:** Frame standing on the floor, from the front and from the side.

## Step 9: Payload rails, front and rear plates

**Goal:** Two rails under the body, the gimbal cross-plate at the front and the LiDAR plate at the rear.  
**Bag:** Bag 9: 2 rails, 12 rail clamps, 24 screws M3 + nuts, front cross-plate (P/S marked), rear plate  
**Time:** about 45 min

![The payload deck from above. Blue dashed parts hang under the body.](figures/asm_deck.svg)

*The payload deck from above. Blue dashed parts hang under the body.*

**Do**

1. Bolt 4 rail clamps under the bottom plate at the blue-marked holes. Slide the 2 rails in, centered.
2. Front cross-plate: P on the left (port), S on the right (starboard), as you sit in the aircraft facing forward.
3. Clamp it to the front of the rails with 4 clamps. Clamp the rear plate to the back with 4 clamps.
4. Measure rail to rail at the front and at the back: must be the same within 1 mm.
5. All M3 at 1.0 N·m. Witness lines.

**Check before moving on**

- [ ] P is on the aircraft's left. S is on the aircraft's right.
- [ ] Rails parallel within 1 mm.

**STOP if**

- The cross-plate holes don't match the clamps. It is the wrong way round; turn it.

**Photo for Claude:** Underside of the aircraft, showing P and S.

## Step 10: Sensors (dummies first)

**Goal:** Every sensor in its place, first as a printed dummy, then the real thing.  
**Bag:** Bag 10: printed dummies, Pixy LR damping plate + 8 balls, ZT30 claw, OAK-D bracket, LiDAR bracket, radio standoffs  
**Time:** about 120 min

![Side view. Pixy LR on the port side, ZT30 beside it on the starboard side, OAK-D on the front, LiDAR under the rear.](figures/asm_sensors.svg)

*Side view. Pixy LR on the port side, ZT30 beside it on the starboard side, OAK-D on the front, LiDAR under the rear.*

**Do**

1. Fit the printed dummies first: Pixy LR + lens, ZT30, OAK-D, JT128.
2. Turn each gimbal dummy slowly through its full sweep by hand. Watch for anything it touches.
3. Only when every sweep is clear: swap the dummies for the real sensors, one at a time.
4. Pixy LR: damping plate with 8 balls on the P side. ZT30: its own quick-release claw on the S side.
5. OAK-D: bracket on the rail ends, 15° down. LiDAR: inverted under the rear plate (Option B).
6. Route cables through the round pass-through hole. Leave a loose loop at each gimbal.

**Check before moving on**

- [ ] Both gimbals sweep fully with at least 10 mm to spare everywhere.
- [ ] No cable is tight at any gimbal angle.

**STOP if**

- Anything touches during a sweep. Do not fit the real sensor.

**Photo for Claude:** Each gimbal at its left and right sweep limit.

## Step 11: Battery sled and balance (CG)

**Goal:** The aircraft hangs level with the battery in place; the right tick mark is written on the pack.  
**Bag:** Bag 11: battery sled, 2 rails, 2 straps, rubber pad; string and plumb line  
**Time:** about 45 min

![String-hang test. The plumb line from the hang point must cross the center mark on the plate.](figures/asm_cg.svg)

*String-hang test. The plumb line from the hang point must cross the center mark on the plate.*

**Do**

1. Fit the sled in the top plate slots. Strap the battery on (no plugs connected).
2. Tie strings to two opposite motor mounts (M1 and M2). Hang the aircraft from the middle.
3. Look at the bubble level on the top plate. Hang the plumb line from the same hook.
4. If it hangs nose down, slide the sled back one tick. Nose up, slide forward. Repeat.
5. Do the same with M3 and M4, then M5 and M6.
6. Write the tick number on the battery with a marker.

**Check before moving on**

- [ ] Bubble centered on all three string pairs; plumb line within 10 mm of the center mark.
- [ ] Tick number written on the pack.

**STOP if**

- You need more than 3 ticks (60 mm) either way. Send Claude a photo.

**Photo for Claude:** Hanging aircraft with the plumb line visible.

## Step 12: Motor order and direction check (props OFF)

**Goal:** Each motor number spins on the right arm and in the right direction, confirmed in QGroundControl.  
**Bag:** Bag 12: none. Laptop with QGroundControl, small strip of tape on each motor bell  
**Time:** about 30 min

![This is what QGroundControl must show for Hexarotor X. If QGC's own picture differs, QGC wins: STOP.](figures/asm_motors.svg)

*This is what QGroundControl must show for Hexarotor X. If QGC's own picture differs, QGC wins: STOP.*

**Do**

1. Props must be OFF. Check twice.
2. Plug each motor signal cable into the autopilot output with the same number (M1 into MAIN 1, and so on).
3. In QGroundControl: Vehicle Setup → Airframe → Hexarotor x (airframe 6001). Reboot.
4. Vehicle Setup → Actuators: outputs MAIN 1 to MAIN 6 set to Motor 1 to Motor 6 (or the board's equivalent).
5. Plug the battery in now. Props still OFF.
6. Vehicle Setup → Actuators. Enable the motor test slider. Spin **Motor 1** at the lowest setting.
7. Look: the motor that spins must be the **right arm**, and the tape on its bell must turn the way the arrow in the picture shows.
8. Repeat for motors 2 to 6.

**Check before moving on**

- [ ] All six spin on the correct arm.
- [ ] All six spin in the direction shown.

**STOP if**

- The wrong motor spins: swap signal cables, never relabel the arms.
- A motor spins backwards: the motor is the wrong kit (CW vs CCW) or wired wrong. Send Claude a video.

**Photo for Claude:** Short video of each motor spinning, with the arm label in view.

## Step 13: Weigh, re-torque, fold test

**Goal:** The frame is weighed, every screw re-checked after a day, and the arms fold and lock cleanly.  
**Bag:** Bag 13: pre-flight card, zip ties  
**Time:** about 45 + 24 h wait min

**Do**

1. Weigh the complete aircraft without battery, then with. Send both numbers to Claude.
2. Unplug the battery. Wait 24 hours. Re-check every screw with the torque screwdriver. Re-draw any witness line that moved.
3. Fold and unfold all six arms three times. Every latch must click.
4. Zip-tie the pre-flight card to the frame.

**Check before moving on**

- [ ] Weights sent; Claude updates the model and the parts list.
- [ ] No witness line moved after 24 hours.
- [ ] All six arms fold and latch three times.

**STOP if**

- A witness line moved after 24 hours.
- Takeoff weight with battery is over 24 kg (53 lb).

**Photo for Claude:** Folded aircraft and unfolded aircraft.

## Pre-flight card

- [ ] Six arms unfolded, six latches clicked, six witness lines aligned
- [ ] Rock each motor by hand: no play
- [ ] Skids and tees tight, legs not cracked
- [ ] Battery on its written tick, both straps tight
- [ ] Gimbals free, lens caps off, cables loose at every gimbal angle
- [ ] GNSS masts up and locked
- [ ] Props on last: CW props on green arms, CCW props on blue arms

## Inspection

| When | What |
|---|---|
| Every flight | Pre-flight card (above) |
| Every 10 flights | Torque check on joint, clamp and motor screws; look for black dust at clamps (fretting); check damper balls for tears |
| After any hard landing | Full inspection; twist every arm by hand; re-measure skid spacing; photo to Claude |
| Every 50 flights | Fold joints off and inspect the latch and hinge pin for wear |
