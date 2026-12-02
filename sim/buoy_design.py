"""
Design study for a REAL test buoy you can build, carry and deploy (pool -> lake -> Chesapeake Bay).

Mass properties are computed from a parts list (not guessed): the ballast is whatever makes the
hull float at the chosen draft, the centre of gravity and pitch inertia follow from where each
part sits. Then: stability (GM), natural periods (Capytaine BEM, lid on), pendulum fit inside the
hull, and expected harvest in pool / bay sea states for single vs double, passive vs active.

Output: results/buoy_design.json, results/buoy_design.png
"""
import json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from parallel import pool
from hydro import buoy_params, mass_props, hydrostatics, raos, natural_periods, bem
from sea import jonswap, components, hinge_motion
from sim import default_params
from ocean_sim import simulate_ocean

DT, T = 1e-3, 300.0
SEEDS = [301, 302]

# ---------------------------------------------------------------- designs
# parts: (name, mass kg or None=ballast, z_centre m rel. waterline, pitch inertia about own centre kg m^2)
def drum_design(draft, keel_depth, water):
    r, H = 0.286, 0.88                      # 55-gal HDPE drum, outer radius / height
    fb = H - draft
    hinge = 0.20                            # pendulum hinge height above waterline
    shell_m = 9.5
    parts = [
        ("drum shell (HDPE)", shell_m, -draft + H / 2, shell_m * (r ** 2 / 2 + H ** 2 / 12)),
        ("pendulum + generator + frame", 2.5, hinge - 0.05, 0.02),
        ("logger, battery, electronics", 1.5, -draft + 0.10, 0.005),
        ("rigid keel rod (steel)", 2.0, -draft - keel_depth / 2, 2.0 * keel_depth ** 2 / 12),
        ("keel weight (lead/steel)", None, -draft - keel_depth, 0.01),
    ]
    return dict(name=f"55-gal drum, draft {draft} m, keel {keel_depth} m, {water}", radius=r, draft=draft,
                freeboard=fb, hinge=hinge, parts=parts, rho=1000.0 if water == "fresh" else 1010.0,
                pend=dict(m1=0.20, m2=0.15, l1=0.12, l2=0.10), inner_radius=r - 0.012, inner_top=fb - 0.02)


def solve_mass(d):
    V = np.pi * d["radius"] ** 2 * d["draft"]
    m_tot = d["rho"] * V
    known = sum(p[1] for p in d["parts"] if p[1] is not None)
    ballast = m_tot - known
    parts = [(n, ballast if m is None else m, z, I) for n, m, z, I in d["parts"]]
    zg = sum(m * z for _, m, z, _ in parts) / m_tot
    I_g = sum(I + m * (z - zg) ** 2 for _, m, z, I in parts)
    return dict(V=V, m_tot=m_tot, ballast=ballast, zg=zg, k_pitch=float(np.sqrt(I_g / m_tot)), parts=parts)


DESIGNS = [drum_design(0.25, 0.60, "brackish"), drum_design(0.30, 0.40, "brackish"), drum_design(0.25, 0.60, "fresh")]
SEAS = {   # (Hs m, Tp s)
    "pool / lake (fresh)": [(0.05, 1.0), (0.10, 1.2), (0.15, 1.5)],
    "Chesapeake Bay (brackish)": [(0.2, 2.0), (0.3, 2.5), (0.4, 2.5), (0.4, 3.0), (0.6, 3.0), (0.6, 3.5), (0.8, 3.5), (0.8, 4.0), (1.0, 4.0)],
}
MAX_STEEP = 1 / 15          # fetch-limited bay chop is steeper than ocean swell; linear theory is strained here


def bp_for(d, mp):
    return buoy_params(radius=d["radius"], draft=d["draft"], freeboard=d["freeboard"], zg=mp["zg"],
                       k_pitch=mp["k_pitch"], pivot_z=d["hinge"], lid=True, rho=d["rho"], mesh_res=(5, 28, 12))


def pend_params(d):
    p, pd = default_params(**d["pend"])
    return p, pd


def run(args):
    di, Hs, Tp, seed = args
    d = DESIGNS[di]; mp = solve_mass(d); bp = bp_for(d, mp)
    wp = 2 * np.pi / Tp
    wc, a, ph = components(lambda w: jonswap(w, Hs, Tp), seed, n=120, wmin=0.3 * wp, wmax=min(3.5 * wp, 14.0))
    hm = hinge_motion(bp, wc, a, ph, T, DT)
    rf = np.clip(hm["t"] / 10, 0, 1)
    ax, az, pdot = hm["ax"] * rf, hm["az"] * rf, hm["phidot"] * rf
    p, pd = pend_params(d)
    out = dict(design=di, Hs=Hs, Tp=Tp, seed=seed, max_pitch_deg=float(np.degrees(np.abs(hm["pitch"]).max())),
               max_heave_m=float(np.abs(hm["heave"]).max()))
    for cn, sg in (("double", 0), ("single", 1)):
        best = -1
        for R in (2.0, 4.0, 8.0, 16.0, 32.0):
            E, mx, lg, iv, _ = simulate_ocean(p, ax, az, pdot, DT, 0, R, 0.0, 0.6, 1.0, np.zeros(4), 20, sg)
            if E / T > best:
                best = E / T; bl = lg; bR = R
        out[f"{cn}_passive_mW"] = best * 1e3; out[f"{cn}_R"] = bR
        bestA = -1
        for c in (0.005, 0.01, 0.02, 0.04, 0.08):
            E, *_ = simulate_ocean(p, ax, az, pdot, DT, 1, 0.0, c, 0.6, 0.85, np.zeros(4), 10 ** 7, sg)
            bestA = max(bestA, E / T - 0.3e-3)
        out[f"{cn}_active_net_mW"] = bestA * 1e3
        # fit check: lowest / outermost / highest point the arms reach (hull frame, small-pitch approx)
        th1, th2 = bl[:, 1], bl[:, 2]
        x2 = pd["l1"] * np.sin(th1) + pd["l2"] * np.sin(th2)
        z1 = -pd["l1"] * np.cos(th1); z2 = z1 - pd["l2"] * np.cos(th2)
        out[f"{cn}_max_reach_x_m"] = float(np.abs(np.r_[x2, pd["l1"] * np.sin(th1)]).max())
        out[f"{cn}_max_z_above_hinge_m"] = float(np.r_[z1, z2].max())
        out[f"{cn}_full_rotations"] = bool(np.abs(th1).max() > np.pi)
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=len(SEEDS))
    SEEDS = list(range(301, 301 + ap.parse_args().seeds))
    summary = []
    # lid check: lid must not change results where the plain BEM is clean (< 4 rad/s)
    d = DESIGNS[0]; mp = solve_mass(d)
    wck = np.linspace(1.0, 4.0, 12)
    A0, B0, F0 = bem({**bp_for(d, mp), "lid": False}, wck); A1, B1, F1 = bem(bp_for(d, mp), wck)
    lid_err = float(np.max(np.abs(np.abs(F1[:, 1]) / np.abs(F0[:, 1]) - 1)))
    print(f"[{'PASS' if lid_err < 0.03 else 'FAIL'}] lid leaves heave excitation unchanged below 4 rad/s: {lid_err:.4f}", flush=True)
    for i, d in enumerate(DESIGNS):
        mp = solve_mass(d); bp = bp_for(d, mp)
        C = hydrostatics(bp); V, m, I55 = mass_props(bp)
        GM = C[2, 2] / (d["rho"] * 9.81 * V)
        tn = natural_periods(bp, np.linspace(1.0, 12.0, 60))
        summary.append(dict(design=d["name"], total_mass_kg=round(mp["m_tot"], 1), ballast_kg=round(mp["ballast"], 1),
                            zg_m=round(mp["zg"], 3), k_pitch_m=round(mp["k_pitch"], 3), GM_m=round(float(GM), 3),
                            stable=bool(GM > 0.05), heave_period_s=round(float(tn["heave"]), 2), pitch_period_s=round(float(tn["pitch"]), 2),
                            parts=[(n, round(m_, 2), round(z, 3)) for n, m_, z, _ in mp["parts"]]))
        print(summary[-1]["design"], {k: v for k, v in summary[-1].items() if k not in ("design", "parts")}, flush=True)
    jobs = []
    for i, d in enumerate(DESIGNS):
        seas = SEAS["pool / lake (fresh)"] if d["rho"] == 1000.0 else SEAS["Chesapeake Bay (brackish)"]
        for Hs, Tp in seas:
            if Hs / (9.81 * Tp ** 2 / (2 * np.pi)) <= MAX_STEEP:
                jobs += [(i, Hs, Tp, s) for s in SEEDS]
    # 'spawn': forking after BLAS/OpenMP work in the parent can deadlock the workers
    with pool() as pl:
        runs = pl.map(run, jobs, chunksize=1)
    table = []
    for i, d in enumerate(DESIGNS):
        for Hs, Tp in sorted({(r["Hs"], r["Tp"]) for r in runs if r["design"] == i}):
            rr = [r for r in runs if r["design"] == i and r["Hs"] == Hs and r["Tp"] == Tp]
            row = dict(design=i, Hs=Hs, Tp=Tp)
            for k in rr[0]:
                if k not in ("design", "Hs", "Tp", "seed"):
                    v = [r[k] for r in rr]
                    row[k] = (max(v) if isinstance(v[0], bool) or "max" in k else float(np.mean(v)))
            table.append(row)
            print(i, Hs, Tp, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items() if k not in ("design", "Hs", "Tp")}, flush=True)
    json.dump(dict(designs=summary, max_steepness=MAX_STEEP, seeds=SEEDS, table=table, lid_check=lid_err),
              open("results/buoy_design.json", "w"), indent=1, default=float)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.3))
    for i, mk in zip(range(len(DESIGNS)), "osD"):
        rr = [r for r in table if r["design"] == i]
        lab = [f"{r['Hs']}/{r['Tp']}" for r in rr]
        ax[0].plot(lab, [r["double_active_net_mW"] for r in rr], mk + "-", label=f"D{i} double active")
        ax[0].plot(lab, [r["double_passive_mW"] for r in rr], mk + "--", label=f"D{i} double passive")
        ax[1].plot(lab, [r["max_pitch_deg"] for r in rr], mk + "-", label=f"D{i}")
    ax[0].set_ylabel("mean power (mW)"); ax[0].set_xlabel("Hs (m) / Tp (s)"); ax[0].legend(fontsize=7); ax[0].grid(alpha=.3)
    ax[0].tick_params(axis="x", rotation=45)
    ax[1].set_ylabel("max pitch (deg)"); ax[1].set_xlabel("Hs (m) / Tp (s)"); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3)
    ax[1].tick_params(axis="x", rotation=45)
    fig.suptitle("Test buoy design study (55-gal drum, small double pendulum)"); fig.tight_layout()
    fig.savefig("results/buoy_design.png", dpi=150)
