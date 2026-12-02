"""
Ocean mode, part 1: hydrodynamics of a floating cylindrical sensor buoy.

Method (standard linear seakeeping, as in WAMIT / WEC-Sim workflows):
  1. Boundary-element method (Capytaine) gives frequency-dependent added mass A(w),
     radiation damping B(w) and wave excitation force F(w) for surge, heave and pitch.
  2. Analytic hydrostatics of a vertical cylinder give the restoring matrix C.
  3. Response amplitude operators (RAOs) solve, for each frequency,
        [-w^2 (M + A) - i w (B + B_visc) + C] X = F
     with time convention Re{ X exp(-i w t) } (Capytaine's convention).

Assumptions (state them to judges):
  - Linear (small-amplitude) waves and motions; deep water; long-crested waves heading +x.
  - Freely floating buoy (slack mooring neglected at wave frequencies).
  - Viscous damping added as a fixed fraction of critical in heave and pitch (default 5%).
  - One-way coupling: the 0.6 kg pendulum does not change the ~400 kg buoy's motion
    (checked in tests_ocean.py by comparing forces).
"""
import hashlib, json, logging, os
import numpy as np

RHO = 1025.0    # seawater density, kg/m^3
G = 9.81
DOFS = ["Surge", "Heave", "Pitch"]
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "bem_cache")


def buoy_params(**over):
    p = dict(
        radius=0.5,        # m
        draft=0.5,         # m below still water line
        freeboard=0.3,     # m above it
        zg=-0.30,          # centre of gravity height relative to waterline (ballasted low)
        k_pitch=0.35,      # pitch radius of gyration about G, m
        pivot_z=0.15,      # pendulum main hinge height relative to waterline, m
        visc_zeta=0.05,    # viscous damping fraction of critical (heave, pitch)
        mesh_res=(6, 32, 14),
        lid=False,         # True: add a lid panel to suppress BEM irregular frequencies (short waves)
        rho=RHO,           # water density: 1025 ocean, ~1010 Chesapeake Bay, 1000 pool/lake
    )
    p.update(over)
    return p


def mass_props(bp):
    V = np.pi * bp["radius"] ** 2 * bp["draft"]
    m = bp.get("rho", RHO) * V
    I55 = m * bp["k_pitch"] ** 2
    return V, m, I55


def hydrostatics(bp):
    """Exact hydrostatic restoring for a vertical cylinder, about G."""
    r, d, zg = bp["radius"], bp["draft"], bp["zg"]
    V, m, _ = mass_props(bp)
    zb = -d / 2
    C = np.zeros((3, 3))
    rho = bp.get("rho", RHO)
    C[1, 1] = rho * G * np.pi * r ** 2
    C[2, 2] = rho * G * (np.pi * r ** 4 / 4 + V * (zb - zg))
    return C


def _key(bp, omegas):
    d = {k: bp[k] for k in ("radius", "draft", "freeboard", "zg", "mesh_res")}
    if bp.get("lid"):
        d["lid"] = True
    if bp.get("rho", RHO) != RHO:
        d["rho"] = bp["rho"]
    s = json.dumps(d, sort_keys=True)
    s += np.round(omegas, 6).tobytes().hex()
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def bem(bp, omegas):
    """Added mass, radiation damping (3x3 per w) and excitation force (3 per w). Cached on disk."""
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, _key(bp, omegas) + ".npz")
    if os.path.exists(f):
        z = np.load(f)
        return z["A"], z["B"], z["F"]
    import capytaine as cpt
    logging.getLogger("capytaine").setLevel(logging.WARNING)
    r, d, fb, zg = bp["radius"], bp["draft"], bp["freeboard"], bp["zg"]
    mesh = cpt.mesh_vertical_cylinder(length=d + fb, radius=r, center=(0, 0, (fb - d) / 2),
                                      resolution=bp["mesh_res"])
    lid = mesh.generate_lid(z=-0.01 * d) if bp.get("lid") else None
    body = cpt.FloatingBody(mesh=mesh, lid_mesh=lid, dofs=cpt.rigid_body_dofs(rotation_center=(0, 0, zg)),
                            center_of_mass=(0, 0, zg), name="buoy").immersed_part()
    RHO_ = bp.get("rho", RHO)
    solver = cpt.BEMSolver()
    probs = [cpt.RadiationProblem(body=body, radiating_dof=dof, omega=w, rho=RHO_)
             for dof in DOFS for w in omegas]
    probs += [cpt.DiffractionProblem(body=body, wave_direction=0.0, omega=w, rho=RHO_) for w in omegas]
    ds = cpt.assemble_dataset(solver.solve_all(probs, progress_bar=False))
    A = ds["added_mass"].sel(influenced_dof=DOFS, radiating_dof=DOFS).values
    B = ds["radiation_damping"].sel(influenced_dof=DOFS, radiating_dof=DOFS).values
    F = ds["excitation_force"].sel(influenced_dof=DOFS).isel(wave_direction=0).values
    np.savez(f, A=A, B=B, F=F, omegas=omegas)
    return A, B, F


def raos(bp, omegas):
    """Complex RAOs (per metre of wave amplitude) for surge [m], heave [m], pitch [rad]."""
    A, B, F = bem(bp, omegas)
    V, m, I55 = mass_props(bp)
    M = np.diag([m, m, I55])
    C = hydrostatics(bp)
    # viscous damping: fraction of critical at each mode's natural frequency
    Bv = np.zeros((3, 3))
    for i in (1, 2):
        wn2 = C[i, i] / (M[i, i] + A[:, i, i])
        j = np.argmin(np.abs(omegas ** 2 - wn2))
        Bv[i, i] = 2 * bp["visc_zeta"] * np.sqrt(C[i, i] * (M[i, i] + A[j, i, i]))
    X = np.zeros((len(omegas), 3), complex)
    for n, w in enumerate(omegas):
        Z = -w ** 2 * (M + A[n]) - 1j * w * (B[n] + Bv) + C
        X[n] = np.linalg.solve(Z, F[n])
    return X


def natural_periods(bp, omegas):
    A, _, _ = bem(bp, omegas)
    V, m, I55 = mass_props(bp)
    C = hydrostatics(bp)
    out = {}
    for name, i, Mi in (("heave", 1, m), ("pitch", 2, I55)):
        wn = np.sqrt(C[i, i] / (Mi + A[:, i, i]))
        n = np.argmin(np.abs(wn - omegas))
        out[name] = 2 * np.pi / wn[n]
    return out
