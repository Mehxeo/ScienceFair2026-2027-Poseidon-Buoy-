"""
POSEIDON CONTROL test rig - parametric CAD (CadQuery). Units: mm.
x = slide (wave) direction, y = depth, z = up. Pendulum swings in the x-z plane.
Dimensions of the pendulum match the pilot simulator placeholders
(l1 = 250 mm, l2 = 200 mm, m1 ~ 0.35 kg, m2 ~ 0.25 kg). Change PARAMS and re-run.
"""
import math, json
import cadquery as cq

P = dict(
    l1=250.0, l2=200.0,          # link lengths hinge-to-hinge / hinge-to-mass
    hinge_z=600.0,               # main hinge height above floor
    th1=25.0, th2=-15.0,         # display pose (deg, absolute from vertical)
    gantry_x=0.0,                # slide position for display
    rail_len=500.0,
)

parts = []   # (name, shape, color rgba, group, note)
C = {
    "wood": (0.80, 0.66, 0.45, 1), "alu": (0.75, 0.77, 0.80, 1), "dark": (0.18, 0.18, 0.20, 1),
    "steel": (0.55, 0.57, 0.60, 1), "brass": (0.80, 0.62, 0.25, 1), "pcb_g": (0.10, 0.45, 0.20, 1),
    "pcb_b": (0.10, 0.25, 0.60, 1), "pcb_k": (0.12, 0.12, 0.14, 1), "pcb_r": (0.70, 0.12, 0.12, 1),
    "pico": (0.10, 0.50, 0.25, 1), "red": (0.85, 0.10, 0.10, 1), "yellow": (0.95, 0.80, 0.10, 1),
    "belt": (0.10, 0.10, 0.10, 1), "white": (0.92, 0.92, 0.90, 1), "box": (0.30, 0.32, 0.36, 1),
    "magnet": (0.70, 0.20, 0.20, 1), "cap": (0.15, 0.30, 0.65, 1), "ceramic": (0.92, 0.90, 0.82, 1),
}


def add(name, shape, color, group, note=""):
    parts.append((name, shape, C[color] if isinstance(color, str) else color, group, note))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().add(cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0)))


def cyl(r, h, p, d):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, h, cq.Vector(*p), cq.Vector(*d)))


def tri_plate(pts_xz, y0, t):
    w = cq.Workplane("XZ", origin=(0, y0 + t, 0)).polyline(pts_xz).close().extrude(t)
    return w


def belt(p1, r1, p2, r2, y0, w, t=1.5):
    """Open belt loop between two pulleys in a plane y=const (p = (x,z))."""
    (x1, z1), (x2, z2) = p1, p2
    outer = (cq.Workplane("XZ", origin=(0, y0 + w, 0)).moveTo(x1, z1).circle(r1 + t)
             .extrude(w).union(cq.Workplane("XZ", origin=(0, y0 + w, 0)).moveTo(x2, z2).circle(r2 + t).extrude(w)))
    # hull approximation: add a quad between tangents
    import numpy as np
    v = np.array([x2 - x1, z2 - z1]); L = np.linalg.norm(v); u = v / L; n = np.array([-u[1], u[0]])
    q = [tuple(np.array(p1) + n * (r1 + t)), tuple(np.array(p2) + n * (r2 + t)),
         tuple(np.array(p2) - n * (r2 + t)), tuple(np.array(p1) - n * (r1 + t))]
    outer = outer.union(cq.Workplane("XZ", origin=(0, y0 + w, 0)).polyline(q).close().extrude(w))
    inner = (cq.Workplane("XZ", origin=(0, y0 + w, 0)).moveTo(x1, z1).circle(r1).extrude(w)
             .union(cq.Workplane("XZ", origin=(0, y0 + w, 0)).moveTo(x2, z2).circle(r2).extrude(w)))
    qi = [tuple(np.array(p1) + n * r1), tuple(np.array(p2) + n * r2),
          tuple(np.array(p2) - n * r2), tuple(np.array(p1) - n * r1)]
    inner = inner.union(cq.Workplane("XZ", origin=(0, y0 + w, 0)).polyline(qi).close().extrude(w))
    return outer.cut(inner)


def pulley(teeth, p_xz, y0, w):
    r = teeth * 2.0 / (2 * math.pi)          # GT2 pitch radius
    x, z = p_xz
    body = cyl(r, w, (x, y0, z), (0, 1, 0))
    fl = cyl(r + 2.5, 1.2, (x, y0 - 1.2, z), (0, 1, 0)).union(cyl(r + 2.5, 1.2, (x, y0 + w, z), (0, 1, 0)))
    return body.union(fl), r


# ============================================================ STATIC BASE
add("Base plate (12–18 mm plywood, 800 x 400)", box(-400, 400, -150, 250, 0, 12), "wood", "Frame")
rail = box(-250, 250, -20, 20, 12, 32)
for yc in (-10, 10):          # T-slots on top face
    rail = rail.cut(box(-251, 251, yc - 3, yc + 3, 26, 33))
for yc in (-20, 20):          # side V-grooves
    rail = rail.cut(box(-251, 251, yc - 3 if yc < 0 else yc - 3, yc + 3, 19, 25))
add("V-Slot 20x40 linear rail, 500 mm (OpenBuilds actuator)", rail, "alu", "Wave maker")
for xs in (-1, 1):
    add(f"Actuator end mount ({'motor' if xs < 0 else 'idler'} side)",
        box(250 * xs - (8 if xs > 0 else 0) + (0 if xs > 0 else -8) * 0, 250 * xs + (8 if xs > 0 else 0) - (0 if xs > 0 else 8) * 0, -30, 30, 12, 75)
        if False else box(min(250 * xs, 250 * xs + 8 * xs), max(250 * xs, 250 * xs + 8 * xs), -30, 30, 12, 75),
        "dark", "Wave maker")
# NEMA 23 stepper behind motor end, shaft along +y
mx, mz = -275.0, 42.0
add("NEMA 23 stepper motor", box(mx - 28.5, mx + 28.5, -95, -39, mz - 28.5 + 0.1, mz + 28.5).union(
    cyl(19, 2, (mx, -39, mz), (0, 1, 0))), "dark", "Wave maker", "57 x 57 x 56 mm, drives the slide belt")
add("Stepper shaft", cyl(3.175, 50, (mx, -39, mz), (0, 1, 0)), "steel", "Wave maker")
pg, rp = pulley(20, (mx, mz), -6, 9)
add("GT2 20T drive pulley (slide)", pg, "alu", "Wave maker")
ig, ri = pulley(20, (275, mz), -6, 9)
add("Idler pulley (slide)", ig, "alu", "Wave maker")
add("GT2 belt (slide)", belt((mx, mz), rp, (275, mz), ri, -5, 7), "belt", "Wave maker")

# ============================================================ MOVING CARRIAGE
gx = P["gantry_x"]
plate_z0, plate_z1 = 50.0, 56.0
add("Gantry plate (V-Slot 20 mm)", box(gx - 64, gx + 64, -44, 44, plate_z0, plate_z1), "alu", "Wave maker")
for wx in (-45, 45):
    for wy in (-31, 31):
        add("V-wheel", cyl(12, 11, (gx + wx, wy, 17), (0, 0, 1)), "dark", "Wave maker")
        add("Wheel standoff", cyl(4, plate_z0 - 28, (gx + wx, wy, 28), (0, 0, 1)), "steel", "Wave maker")
add("Belt clamp", box(gx - 15, gx + 15, -8, 8, 44, plate_z0), "dark", "Wave maker")
add("Base accelerometer (LIS3DH breakout)", box(gx + 30, gx + 50, 12, 27, plate_z1, plate_z1 + 1.6), "pcb_b", "Sensors",
    "Logs real base motion")

# mast + gussets + top arm
mast_y0, mast_y1 = -42.0, -22.0
hz = P["hinge_z"]
add("Mast, 2020 extrusion, 590 mm", box(gx - 10, gx + 10, mast_y0, mast_y1, plate_z1, hz + 40), "alu", "Frame")
for s in (-1, 1):
    pts = [(gx + s * 10, plate_z1), (gx + s * 62, plate_z1), (gx + s * 10, plate_z1 + 160)]
    add("Corner gusset (5 mm aluminum)", tri_plate(pts, mast_y0 + 7.5, 5), "alu", "Frame")
add("Top arm, 2020 extrusion, 150 mm", box(gx - 10, gx + 10, mast_y0, 110, hz + 20, hz + 40), "alu", "Frame")
# bearing plates (two vertical plates hanging from the arm)
for y0 in (48.0, 100.0):
    add("Bearing plate (6 mm aluminum)", box(gx - 32, gx + 32, y0, y0 + 6, 440, hz + 20), "alu", "Drivetrain")
    add("Flange bearing 608 / KFL08", cyl(11, 9, (gx, y0 - 1.5, hz), (0, 1, 0)), "steel", "Drivetrain")
    add("Flange bearing (intermediate shaft)", cyl(9, 8, (gx, y0 - 1, 530), (0, 1, 0)), "steel", "Drivetrain")

# ============================================================ DRIVETRAIN (1:18.4 two-stage GT2)
add("Main hinge shaft, 8 mm", cyl(4, 108, (gx, 14, hz), (0, 1, 0)), "steel", "Drivetrain", "Carries upper link")
add("Intermediate shaft, 6 mm", cyl(3, 62, (gx, 44, 530), (0, 1, 0)), "steel", "Drivetrain")
p60a, r60a = pulley(60, (gx, hz), 70, 8)
add("GT2 60T pulley, stage 1 (on hinge shaft)", p60a, "alu", "Drivetrain")
p14a, r14a = pulley(14, (gx, 530), 70, 8)
add("GT2 14T pulley, stage 1", p14a, "alu", "Drivetrain")
add("GT2 belt, stage 1", belt((gx, hz), r60a, (gx, 530), r14a, 70.5, 6), "belt", "Drivetrain")
p60b, r60b = pulley(60, (gx, 530), 84, 8)
add("GT2 60T pulley, stage 2", p60b, "alu", "Drivetrain")
gen_z = 462.0
p14b, r14b = pulley(14, (gx, gen_z), 84, 8)
add("GT2 14T pulley, stage 2 (on generator)", p14b, "alu", "Drivetrain")
add("GT2 belt, stage 2", belt((gx, 530), r60b, (gx, gen_z), r14b, 84.5, 6), "belt", "Drivetrain")
add("Generator: 12 V brushed DC motor (your existing motor)", cyl(18.5, 55, (gx, -10, gen_z), (0, 1, 0)), "dark", "Drivetrain",
    "~Ke 0.038 V/(rad/s); x18.4 step-up -> ~0.7 V/(rad/s) at hinge")
add("Generator end cap", cyl(14, 4, (gx, -14, gen_z), (0, 1, 0)), "red", "Drivetrain")
add("Generator shaft", cyl(3, 50, (gx, 45, gen_z), (0, 1, 0)), "steel", "Drivetrain")
add("Generator mount bracket", box(gx - 25, gx + 25, 45, 48, gen_z - 25, gen_z + 25), "dark", "Drivetrain")

# hinge-1 encoder at rear of shaft (sensor fixed to frame, magnet on shaft)
add("Diametric magnet 6x2.5 (hinge 1)", cyl(3, 2.5, (gx, 11.5, hz), (0, 1, 0)), "magnet", "Sensors")
add("AS5600 encoder, hinge 1", box(gx - 11.5, gx + 11.5, 7.5, 9.1, hz - 11.5, hz + 11.5), "pcb_b", "Sensors",
    "Upper-arm angle")
add("Encoder bracket", box(gx - 11.5, gx + 11.5, mast_y1, 7.5, hz + 11.5, hz + 14), "dark", "Sensors")

# ============================================================ PENDULUM
th1, th2 = math.radians(P["th1"]), math.radians(P["th2"])
l1, l2 = P["l1"], P["l2"]
y_l1 = 112.0        # upper link plane (front of front bearing plate)


def place(shape, pivot_x, pivot_z, ang):
    return shape.rotate((0, 0, 0), (0, 1, 0), -math.degrees(ang)).translate((pivot_x, 0, pivot_z))


hub = cyl(14, 8, (0, y_l1, 0), (0, 1, 0))
link1 = box(-12.5, 12.5, y_l1 + 1, y_l1 + 7, -l1 - 12, 14).union(hub)
add("Upper link, 25 x 6 mm aluminum bar", place(link1, gx, hz, th1), "alu", "Pendulum", f"{l1:.0f} mm hinge to hinge")
h2x, h2z = gx + l1 * math.sin(th1), hz - l1 * math.cos(th1)
m1 = cyl(25, 22, (0, y_l1 - 22, 0), (0, 1, 0))
add("Upper mass, steel disc 50 x 22 (~0.34 kg)", place(m1, h2x, h2z, th1), "brass", "Pendulum")
add("Elbow shaft 6 mm + bearing", place(cyl(3, 34, (0, y_l1 - 2, 0), (0, 1, 0)), h2x, h2z, th1), "steel", "Pendulum")
y_l2 = y_l1 + 9
link2 = box(-10, 10, y_l2, y_l2 + 6, -l2 - 5, 12).union(cyl(11, 6, (0, y_l2, 0), (0, 1, 0)))
add("Lower link, 20 x 6 mm aluminum bar", place(link2, h2x, h2z, th2), "alu", "Pendulum", f"{l2:.0f} mm hinge to mass")
m2 = cyl(22.5, 20, (0, y_l2 + 6, -l2), (0, 1, 0))
add("Lower mass, steel disc 45 x 20 (~0.25 kg)", place(m2, h2x, h2z, th2), "brass", "Pendulum")
add("Diametric magnet (hinge 2)", place(cyl(3, 2.5, (0, y_l2 + 6, 0), (0, 1, 0)), h2x, h2z, th2), "magnet", "Sensors")
enc2 = box(-11.5, 11.5, y_l2 + 11, y_l2 + 12.6, -11.5, 11.5).union(box(-11.5, -8, y_l1 + 7, y_l2 + 11, -11.5, 11.5))
add("AS5600 encoder, hinge 2 (on upper link)", place(enc2, h2x, h2z, th1), "pcb_b", "Sensors", "Lower-arm angle")

# ============================================================ ELECTRONICS
bx0, bx1, by0, by1 = 90.0, 330.0, -140.0, -55.0
enc_box = box(bx0, bx1, by0, by1, 12, 67).cut(box(bx0 + 3, bx1 - 3, by0 + 3, by1 - 3, 15, 68))
add("Electronics enclosure (open top)", enc_box, "box", "Electronics")
pz = 22.0
add("Perfboard 220 x 75", box(bx0 + 10, bx1 - 10, by0 + 5, by1 - 5, pz - 1.6, pz), "pcb_g", "Electronics")
add("Raspberry Pi Pico 2 #1 (logger)", box(bx0 + 15, bx0 + 66, by0 + 10, by0 + 31, pz, pz + 4), "pico", "Electronics")
add("Raspberry Pi Pico 2 #2 (logger)", box(bx0 + 15, bx0 + 66, by0 + 40, by0 + 61, pz, pz + 4), "pico", "Electronics")
add("INA228 power monitor #1 (harvester bus)", box(bx0 + 75, bx0 + 98, by0 + 10, by0 + 28, pz, pz + 2.5), "pcb_r", "Electronics")
add("INA228 power monitor #2 (controller supply)", box(bx0 + 75, bx0 + 98, by0 + 40, by0 + 58, pz, pz + 2.5), "pcb_r", "Electronics")
add("STM32 NUCLEO-L031K6 (controller)", box(bx0 + 105, bx0 + 155, by0 + 10, by0 + 28, pz, pz + 6), "white", "Electronics")
add("DRV8874 H-bridge (active converter)", box(bx0 + 105, bx0 + 125, by0 + 40, by0 + 58, pz, pz + 4), "pcb_b", "Electronics")
for i in range(8):
    add(f"Wirewound resistor 5 W #{i+1} (load bank)", box(bx0 + 162 + i * 0, bx0 + 184, by0 + 8 + i * 9, by0 + 15 + i * 9, pz, pz + 8)
        if False else box(bx0 + 165, bx0 + 187, by0 + 8 + i * 8.5, by0 + 15 + i * 8.5, pz, pz + 8), "ceramic", "Electronics")
for i in range(8):
    add(f"Logic-level MOSFET #{i+1}", box(bx0 + 192, bx0 + 196.5, by0 + 9 + i * 8.5, by0 + 15 + i * 8.5, pz, pz + 12), "dark", "Electronics")
for i in range(4):
    add(f"Schottky diode #{i+1} (bridge)", cyl(1.4, 5, (bx0 + 130 + i * 6, by0 + 66, pz + 1.4), (0, 1, 0)), "dark", "Electronics")
for i in range(2):
    add(f"Supercapacitor 5 F #{i+1}", cyl(8, 25, (bx0 + 210 - i * 0 + 6, by0 + 22 + i * 24, pz), (0, 0, 1))
        if False else cyl(8, 25, (bx0 + 212, by0 + 25 + i * 22, pz), (0, 0, 1)), "cap", "Electronics")
add("Fuse holder", box(bx0 + 135, bx0 + 155, by0 + 46, by0 + 54, pz, pz + 8), "dark", "Electronics")
add("Terminal block", box(bx0 + 15, bx0 + 60, by0 + 66, by0 + 74, pz, pz + 10), "yellow" if False else "pcb_k", "Electronics")

add("TI BQ25570EVM (optional demo)", box(150, 200, 170, 210, 12, 13.6), "pcb_r", "Electronics", "Optional, stage C")
add("Nordic PPK2 power profiler (bench meter)", box(260, 324, 165, 203, 12, 24), "white", "Electronics",
    "Measures controller power, uA to A")
estop = box(-385, -315, 170, 240, 12, 72).union(cyl(20, 14, (-350, 205, 72), (0, 0, 1)))
add("Emergency stop box", box(-385, -315, 170, 240, 12, 72), "yellow", "Safety")
add("E-stop mushroom button", cyl(20, 14, (-350, 205, 72), (0, 0, 1)).union(cyl(8, 6, (-350, 205, 66), (0, 0, 1))), "red", "Safety")

# ============================================================ EXPORT
assy = cq.Assembly(name="poseidon_rig")
meta = []
for i, (name, shape, col, group, note) in enumerate(parts):
    nm = f"p{i:03d}"
    assy.add(shape, name=nm, color=cq.Color(*col))
    meta.append(dict(id=nm, name=name, group=group, note=note, color=col))
if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    assy.export(f"{out}/poseidon_rig.step")
    assy.export(f"{out}/poseidon_rig.glb")
    json.dump(dict(params=P, parts=meta), open(f"{out}/parts.json", "w"), indent=1)
    print(len(parts), "parts exported")
