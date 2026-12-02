# How to Build the Poseidon Control Test Rig

Copied from the Google Doc "How to Build the Test Rig (tutorial)" (Nov 19, 2026). Renders are in `cad/renders/`; the CAD source is in `cad/`. AI-written build guide (Claude); disclose on Form 2A.

## What you're building

The rig is a double pendulum hanging from a carriage that a stepper motor slides back and forth to imitate waves. The pendulum turns a generator through a belt step-up, and the electronics measure every milliwatt in and out. Explore it part by part in the interactive 3D model (`cad/site/index_inline.html`, or https://claude.ai/artifact/Wja143tSnrVf4uP1DQhTTT).

| Spec | Value | Why |
|---|---|---|
| Footprint | 800 × 400 mm base, 640 mm tall | Fits a lab bench |
| Main hinge height | 600 mm above the base | Pendulum (450 mm + mass) clears the rail |
| Upper link | 250 mm hinge-to-hinge, 0.34 kg end mass | Matches the simulator |
| Lower link | 200 mm hinge-to-mass, 0.25 kg end mass | Matches the simulator |
| Natural modes | about 0.81 and 1.74 Hz | Inside the wave band you'll drive (0.45–1.05 Hz) |
| Belt step-up | two stages of 60T:14T = 1:18.4 | Lifts generator voltage above the diode drop |
| Slide travel | 345 mm (±172 mm) | Waves need about ±8 cm |

**How it works, in one line per part:**

1. The **wave maker** (rail, NEMA 23 stepper, belt, gantry plate) plays back the same irregular motion every trial.
2. The **frame** (mast, gussets, top arm) rides on the gantry and holds the hinge.
3. The **drivetrain** turns slow pendulum swings into fast generator spins.
4. The **sensors** record both arm angles and the real base motion.
5. The **electronics** switch loads, run the active converter, and log energy.

All dimensions are starting points from the simulator. If your existing prototype differs, keep its geometry and change the CAD parameters (last section).

## Before you start

Get your adult sponsor's sign-off and check your fair's SRC requirements (and Form 7 for a continuation) before you cut or wire anything. A swinging 0.6 kg pendulum and a motor-driven slide can pinch fingers and hit faces.

**Safety rules for every session:**

- Wear safety glasses whenever the slide or pendulum moves.
- Keep the e-stop within reach, and test it at the start of every session.
- Build a clear polycarbonate guard around the pendulum's swing (not in the CAD model; about 500 × 400 mm, 3 mm sheet).
- Fit padded mechanical stops at about ±100° on the upper link so the arm can't wind its cable around the hinge.
- Keep every power supply at or under 24 V DC, fuse it, and discharge capacitors before rewiring.
- Never leave the rig running unattended.

**Tools:**

| Tool | Used for |
|---|---|
| Hex keys (M3, M5), screwdrivers | Extrusion and V-slot hardware |
| Drill + 8 mm and 6 mm bits, center punch | Bearing and shaft holes in plates and links |
| Hacksaw or chop saw, file | Cutting aluminum bar and extrusion |
| Calipers, square, scale (0.1 g) | Measuring parts and masses |
| Soldering iron, multimeter, wire strippers | Electronics |
| Laptop with Thonny (MicroPython) and STM32CubeIDE or Arduino IDE | Firmware |

**Not in the parts sheet yet (add about $25):** two 608 and two 6 mm flange bearings, 8 mm and 6 mm steel shafts, two 220 mm closed GT2 belts, M5 T-nuts and screws, a 2200 µF 25 V capacitor and a 15 V TVS diode for the active-converter bus, and the steel discs (or have them cut from bar stock).

## Step 1: Base and wave maker

The goal is a slide that repeats the same motion within a millimeter every run. If your existing drawer-slide rig already does that with logged position, keep it and skip to Step 2.

1. **Cut the base:** 800 × 400 mm of 12–18 mm plywood. Mark a centerline 150 mm from the back edge; the rail runs along it.
2. **Assemble the OpenBuilds NEMA 23 belt actuator** following its build guide, but leave the belt loose for now.
3. **Mount the rail** on the centerline with M5 screws into T-nuts, motor end on the left. Check it's flat with a straightedge; shim under the end mounts if it rocks.
4. **Fit the NEMA 23 motor** to the motor-end plate, with its 20T pulley lined up with the idler.
5. **Tension the belt** until it twangs like a low guitar string, then clamp it to the gantry plate.
6. **Wire the stepper driver** (DM542-class) to the motor and a 24 V supply. Route the 24 V through the e-stop's normally closed contact so the e-stop kills motor power.
7. **Test by hand first:** with the power off, slide the gantry end to end. It should roll smoothly with no tight spots. Adjust the V-wheel eccentric nuts until there's no wobble but no binding.

**Check before moving on:** command a 20 mm move 20 times and measure the end position each time. The spread should be under 0.5 mm. If it's worse, the belt is slipping or the wheels are loose.

## Step 2: Mast, top arm and bearing plates

The frame has to be stiff: if the mast flexes, it steals energy from the pendulum and adds a wobble the simulator doesn't know about.

1. **Cut the extrusion:** one 2020 piece at 590 mm (mast) and one at 150 mm (top arm).
2. **Bolt the mast upright** to the back half of the gantry plate with two M5 screws and T-nuts. Check it's vertical in both directions with a square.
3. **Add the two triangular gussets** (5 mm aluminum, about 52 × 160 mm legs), one on each side of the mast, bolted to the plate and the mast. These stop the mast rocking along the slide direction, which is the direction of the wave forcing.
4. **Fix the top arm** to the top of the mast with a corner bracket so it points forward, toward the front of the base.
5. **Make the two bearing plates:** 64 × 180 × 6 mm aluminum. Drill, on the vertical centerline, an 8 mm-bearing hole 20 mm from the top (main hinge) and a 6 mm-bearing hole 90 mm from the top (intermediate shaft). Clamp both plates together and drill them as a pair so the holes line up.
6. **Hang the plates** from the top arm 52 mm apart (front plate at the arm's front end), and press in the flange bearings.

**Check before moving on:** push the top of the mast sideways with a finger. It should feel solid, not springy. Slide an 8 mm rod through both bearings: it should spin freely with no binding.

## Step 3: Drivetrain

The belts multiply the pendulum's speed by 18.4, so a swing of 3 rad/s spins the generator at about 55 rad/s (530 rpm). Without that, a small DC motor makes less voltage than the diodes eat.

ratio = (60/14)² = 18.4, and Ke(hinge) = 18.4 × Ke(motor).

**Measure your motor's Ke before buying pulleys** (Step 7 shows how). Aim for a hinge-referred Ke of about 0.5–1.0 V·s/rad. If your motor's Ke is already large (a stepper used as a generator often is), you may need only one stage.

1. **Main hinge shaft (8 mm, ~108 mm long):** slide it through both bearings. Fix the 60T pulley on it between the plates with its grub screws on a filed flat. Leave 12 mm sticking out the front for the upper link and 15 mm out the back for the encoder magnet.
2. **Intermediate shaft (6 mm, ~62 mm):** 70 mm below the hinge. It carries a 14T pulley (stage 1, lined up with the hinge's 60T) and a 60T pulley (stage 2).
3. **Generator:** mount it on the rear plate with a bracket, shaft pointing forward through a 10 mm clearance hole about 68 mm below the intermediate shaft, with its 14T pulley lined up with the stage-2 60T. Make the bracket's screw holes into 5 mm slots: sliding the motor down is how you tension belt 2.
4. **Belts:** each stage needs a closed GT2 belt of about 217 mm; buy 220 mm (110 teeth) and use the slot to take up the 1.5 mm difference.
   Belt length L ≈ 2C + (π/2)(D1 + D2) + (D1 − D2)²/(4C) = 2(70) + (π/2)(38.2 + 8.9) + 29.3²/280 ≈ 217 mm.
5. **Tension:** each belt should deflect about 3 mm under light finger pressure. Too tight adds friction, which shows up as lost energy in Step 7's decay test.

**Check before moving on:** with the generator leads unconnected, give the hinge shaft a flick. It should coast for several seconds. Then short the generator leads together and flick again: it should stop noticeably faster. That's the electrical braking your whole project is about.

## Step 4: Pendulum links and masses

Measure and record everything here, because these numbers go straight into the simulator. A 5 mm error in a link length shifts the natural frequency by about 1%.

1. **Upper link:** cut a 25 × 6 mm aluminum bar to about 280 mm. Drill an 8 mm hole 14 mm from the top (main hinge) and a bearing hole for the 6 mm elbow shaft exactly 250 mm below it. Clamp it to the front of the hinge shaft with a shaft collar or a clamping hub.
2. **Upper mass:** a 50 mm steel disc, 22 mm thick (about 0.34 kg), bolted behind the upper link, centered on the elbow hole.
3. **Elbow joint:** a 6 mm shaft in a flange bearing on the upper link, with the lower link fixed to its front end.
4. **Lower link:** cut a 20 × 6 mm bar to about 220 mm. Drill a 6 mm hole 12 mm from the top; the lower mass center sits 200 mm below it.
5. **Lower mass:** a 45 mm steel disc, 20 mm thick (about 0.25 kg).
6. **Mechanical stops:** add padded stops (rubber bumpers on a bolt) that stop the upper link at about ±100°.

**Record in your notebook:** each link's mass, length, and center-of-mass position (balance it on a knife edge). Also each mass on a 0.1 g scale and the measured hinge-to-hinge distances.

**Check before moving on:** hold the upper link still and swing the lower one. It should swing for over 30 seconds. Then let the whole pendulum hang and time 20 small swings. Divide by 20 to get the period, and compare with the simulator's prediction of about 1.23 s (0.81 Hz).

## Step 5: Sensors

Three sensors give you the full mechanical picture: both arm angles and the real base motion. Each AS5600 reads a small magnet glued to the end of a shaft that turns.

1. **Hinge-1 encoder:** glue a 6 mm diametric magnet centered on the rear end of the main hinge shaft (epoxy; center it to within 0.5 mm). Mount the AS5600 board on a small bracket from the mast so the chip faces the magnet with a 1–2 mm gap.
2. **Hinge-2 encoder:** glue a magnet on the front end of the elbow shaft. Mount the second AS5600 on an L-bracket fixed to the upper link, so it rides with the upper link and measures the lower link relative to it.
3. **Base accelerometer:** stick the LIS3DH board flat on the gantry plate with its X axis along the rail.
4. **Cable for the moving encoder:** run a thin 4-wire cable (silicone-insulated) along the upper link. Leave a loose service loop at the main hinge and strain-relieve both ends with zip ties. The stops from Step 4 keep it from winding up.

**Watch out:** every AS5600 has the same I²C address (0x36), so two can't share one bus. Put each on its own I²C bus of the logger Pico, as in the wiring table below.

**Check before moving on:** rotate each arm slowly by hand through a full swing while printing raw angles. The reading should change smoothly with no jumps except at the 0/360° wrap, and should return to the same value at rest.

## Step 6: Electronics and wiring

The rule that matters most: harvested energy is measured on the bus (INA228 #1), and the controller's own power on its supply (INA228 #2). Net energy is the first minus the second.

The generator connects to either the diode bridge (passive tests) or the H-bridge (active tests) through a terminal block, so swapping modes means moving two wires.

| From | To | Notes |
|---|---|---|
| Generator leads | Terminal block → Schottky bridge AC pins *or* DRV8874 OUT1/OUT2 | Never connect both at once |
| Bridge DC+ | INA228 #1 IN+ → IN− → load bank common | High-side current sense |
| Each 5 W resistor | Drain of its own AO3400 MOSFET, source to ground | Parallel combinations give the load values |
| MOSFET gates | Nucleo D2–D9, each through 100 Ω, 100 kΩ pull-down to ground | Pull-downs keep loads off at reset |
| DRV8874 VM | 12 V bus: bench supply + 2200 µF cap + 15 V TVS diode | INA228 #1 in series reads energy in both directions |
| DRV8874 IN1/IN2, IPROPI | Nucleo PWM pins and ADC pin | Current loop for active damping |
| Nucleo 3.3 V supply | Through INA228 #2 (and the PPK2 for µA checks) | This is the controller-cost measurement |
| AS5600 #1, LIS3DH, both INA228s | Logger Pico I²C0 (GP4 SDA, GP5 SCL) | Set INA228 addresses to 0x40 and 0x41 with the A0 pad |
| AS5600 #2 | Logger Pico I²C1 (GP6 SDA, GP7 SCL) | Same address as #1, so it needs its own bus |
| Wave Pico GP2/GP3 | DM542 PUL− / DIR− (PUL+ / DIR+ to 5 V) | Check your driver's input wiring diagram |
| Wave Pico GP15 | Logger Pico GP15 | Sync pulse at trial start |
| 24 V supply | Fuse → e-stop NC contact → DM542 V+ | E-stop kills slide power |
| All grounds | One star point on the perfboard | Except the 24 V side, joined at a single point |

**Check before moving on:** with the generator disconnected, power everything up and read both INA228s. The bus should read about 0 mA. The Nucleo should read its idle current, and the PPK2 should agree with INA228 #2 to within its resolution.

## Step 7: First power-up and calibration

Calibration replaces the simulator's placeholder numbers with your rig's real ones. Do these in order, and write every result in the notebook with the date and temperature. (Since Nov 28: put measured values in `sim/data/rig_params.json`, template `sim/data/rig_params_TEMPLATE.json`; the simulator loads them automatically.)

| Measure | How | Simulator name | Placeholder |
|---|---|---|---|
| Winding resistance | Multimeter across the generator leads, turning the shaft a little between 5 readings; average them | Rw | 4 Ω |
| Ke (motor) | Spin the generator shaft with a drill at 3 speeds; log open-circuit voltage (through a divider) and speed from the hinge encoder × 18.4. Ke = slope of volts vs rad/s | Ke = Ke_motor × 18.4 | 0.76 V·s/rad |
| Diode drop | Bench supply → bridge → 100 Ω resistor; read the voltage across the bridge at 1, 10 and 50 mA | Vd | 0.5 V |
| Friction | Release the pendulum from 30° with the generator open; log 60 s of angle. Straight-line amplitude decay means dry friction; exponential means viscous | c1, tauc | 0.004 |
| Inertia | Time 20 small swings of each link alone, compare with the point-mass formula | m1, l1, … | see Step 4 |
| Controller power | Power the Nucleo from the PPK2 for 5 minutes running each controller; read the average | P_AUX | 0.25 mW |
| Converter efficiency | INA228 on both sides of the active converter at 3 power levels | ETA | 0.85 |

Then re-run the checks (`python3 run_all.py --quick`).

**The go/no-go test:** run a fixed-load sweep on the real rig: same forcing, all 8 resistors, 3 repeats each. Compare the measured energy with the simulator's. If they disagree by more than about 20%, find out why (friction, belt slip, a wrong Ke) before testing any controller.

## Step 8: Running a paired trial

A paired trial runs every controller on the exact same wave sequence, so the only difference between runs is the controller. That's what makes a 5% difference believable.

1. **Generate the wave file** on the laptop from a fixed seed (the simulator's make_excitation does this) and copy it to the wave-maker Pico as a list of positions at 100 Hz.
2. **Reset:** pendulum hanging at rest, storage capacitor at the same starting voltage (write it down), controller in its default state.
3. **Start logging first,** then send the start pulse. The wave Pico plays the sequence and raises a sync line the logger timestamps.
4. **Run the full 300 s.** Don't touch the rig. Stop early only for a safety reason, and log why.
5. **Repeat for each controller** in a shuffled order (write the order down beforehand), at least 10 different wave sequences.
6. **Analyze:** for each sequence, net energy = energy from INA228 #1 minus energy from INA228 #2, both integrated over the run. Then compute the paired difference vs the best fixed resistor, as in experiments.py.

**Rules that keep the result honest:** decide the controller settings on practice sequences before you run the final ones; never drop a run because the result looks bad; keep every raw log file, unedited.

## Editing the CAD model

The model is code, so changing a dimension means changing one number and re-running it. It was written in [CadQuery](https://cadquery.readthedocs.io/), a free Python CAD library; the files are in `cad/`.

| File | What it is |
|---|---|
| out/poseidon_rig.step | The exact model. Opens in Onshape (free for students), Fusion 360, FreeCAD or SolidWorks for drawings and edits |
| rig.py | The parametric source: every part, dimension and color |
| out/poseidon_rig.glb | Mesh used by the 3D viewer |
| render.py | Makes quick PNG previews |

**To change the rig to match your prototype:**

1. Install it: `pip install cadquery`.
2. Open rig.py and edit the P dictionary at the top: l1, l2 (link lengths), hinge_z (hinge height), th1, th2 (the pose it's drawn in), gantry_x (slide position).
3. Run `python3 rig.py out` to write a new STEP and GLB.
4. Import the STEP into Onshape to make 2D drawings with hole positions for the plates and links before you drill.

**Learning it from scratch:** each part in rig.py is a box or cylinder placed with exact coordinates (box(x0, x1, y0, y1, z0, z1), cyl(radius, length, point, direction)). Read the base plate and rail first, then the pendulum section, which shows how parts are rotated about the hinge with place(). The [CadQuery examples page](https://cadquery.readthedocs.io/en/latest/examples.html) covers holes, fillets and assemblies once you want more detail.
