"""
Pilot simulation campaign: S1 passive map -> table for COAST-lite -> dev tuning
-> locked test set (paired) -> robustness to model mismatch.
Outputs results/*.json, results/*.npz and figures/*.png
"""
import json, os, time
import numpy as np
from multiprocessing import Pool
from sim import default_params, simulate, make_excitation

os.makedirs("results", exist_ok=True)
DT = 1e-3
BANK = np.array([1, 2, 4, 8, 16, 32, 64, 128, 256.0])
FPS = np.linspace(0.45, 1.05, 7)
SXS = np.geomspace(0.005, 0.02, 5)
CTRL_DT, WIN = 0.5, 4.0
P_AUX = 0.25e-3      # W, assumed MCU + ADC sensing average (placeholder; measure!)
E_SW = 20e-6         # J per load switch (placeholder)
z3 = np.zeros((1, 1, 2)); zb = np.zeros(1, np.int64); zg = np.zeros((1, 1)); zo = np.zeros(1, np.int64)
P0, PD = default_params()


def sim_call(p, acc, policy, r0=0, pol_f=None, tf=z3, tb=zb, tg=zg, orc=zo,
             p_aux=P_AUX, bank=BANK, log_every=1000):
    pol_f = np.zeros(3) if pol_f is None else np.asarray(pol_f, float)
    return simulate(p, acc, DT, bank, policy, r0, pol_f, tf, tb, tg, orc,
                    CTRL_DT, WIN, np.zeros(4), p_aux if policy else 0.0,
                    E_SW, log_every)


# ---------------------------------------------------------------- S1 grid
def grid_job(args):
    ci, fp, sx, seed, pvec = args
    rng = np.random.default_rng(seed)
    acc, disp, t = make_excitation(rng, 120.0, DT, [(fp, sx)])
    E = np.zeros(len(BANK)); feat = np.zeros((len(BANK), 2))
    for r, R in enumerate(BANK):
        e, _, _, log = sim_call(pvec, acc, 0, bank=np.array([R]), log_every=5)
        m = log[:, 0] > 15.0
        P = log[m, 4]
        on = P > 0
        pulses = np.sum(on[1:] & ~on[:-1])
        Tm = log[m, 0][-1] - log[m, 0][0]
        E[r] = e
        feat[r] = (pulses / Tm, P.mean())
    return ci, E, feat, float(np.abs(disp).max())


def build_table(pvec, seeds=(11, 12)):
    jobs = []
    cells = [(fp, sx) for fp in FPS for sx in SXS]
    for ci, (fp, sx) in enumerate(cells):
        for s in seeds:
            jobs.append((ci, fp, sx, 7000 + 97 * ci + s, pvec))
    with Pool(2) as pool:
        out = pool.map(grid_job, jobs)
    nC = len(cells)
    E = np.zeros((nC, len(BANK))); F = np.zeros((nC, len(BANK), 2)); cnt = np.zeros(nC)
    maxdisp = np.zeros(nC)
    for ci, e, f, md in out:
        E[ci] += e; F[ci] += f; cnt[ci] += 1; maxdisp[ci] = max(maxdisp[ci], md)
    E /= cnt[:, None]; F /= cnt[:, None, None]
    best = np.argmax(E, axis=1).astype(np.int64)
    gain = E[np.arange(nC), best][:, None] / np.maximum(E, 1e-12) - 1.0
    return dict(cells=np.array(cells), E=E, F=F, best=best, gain=gain, maxdisp=maxdisp)


# ---------------------------------------------------------------- sequences
def draw_sequence(seed, nseg=3, T=300.0):
    rng = np.random.default_rng(seed)
    segs = [(rng.uniform(0.45, 1.05), float(np.exp(rng.uniform(np.log(0.005), np.log(0.02)))))
            for _ in range(nseg)]
    acc, disp, t = make_excitation(rng, T, DT, segs)
    return segs, acc, disp


def oracle_indices(segs, table, T=300.0):
    n = int(round(T / CTRL_DT))
    idx = np.zeros(n, np.int64)
    cells = table["cells"]
    for k in range(n):
        s = min(int((k * CTRL_DT) / (T / len(segs))), len(segs) - 1)
        fp, sx = segs[s]
        d = ((cells[:, 0] - fp) / 0.1) ** 2 + (np.log(cells[:, 1] / sx) / 0.35) ** 2
        idx[k] = table["best"][np.argmin(d)]
    return idx


def eval_job(args):
    seed, policies, table, pvec = args
    segs, acc, disp = draw_sequence(seed)
    tf, tb, tg = table["F"], table["best"], table["gain"]
    out = {"seed": seed, "segs": segs, "maxdisp": float(np.abs(disp).max())}
    for name, (pol, r0, pf) in policies.items():
        orc = oracle_indices(segs, table) if pol == 4 else zo
        e, ea, ns, _ = sim_call(pvec, acc, pol, r0, pf, tf, tb, tg, orc)
        out[name] = (e, ea, ns)
    return out


def run_set(seeds, policies, table, pvec):
    with Pool(2) as pool:
        return pool.map(eval_job, [(s, policies, table, pvec) for s in seeds])


def net(res, name):
    return np.array([r[name][0] - r[name][1] for r in res])


def gross(res, name):
    return np.array([r[name][0] for r in res])


def paired_boot(d, n=10000, seed=0):
    rng = np.random.default_rng(seed)
    bs = rng.choice(d, size=(n, len(d)), replace=True).mean(axis=1)
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


if __name__ == "__main__":
    t0 = time.time()
    # ---- S1 passive map + COAST table (development physics) ----
    table = build_table(P0)
    np.savez("results/table.npz", **table)
    print(f"[S1] table built {time.time()-t0:.0f}s")

    # ---- Dev set: choose fixed R, tune MPPT/THRESH/SCHED ----
    dev_seeds = list(range(100, 130))
    fixed_pols = {f"FIX_{int(R)}": (0, r, None) for r, R in enumerate(BANK)}
    dev_fixed = run_set(dev_seeds, fixed_pols, table, P0)
    dev_means = {k: gross(dev_fixed, k).mean() for k in fixed_pols}
    best_fix_name = max(dev_means, key=dev_means.get)
    r_fix = list(fixed_pols).index(best_fix_name)
    print("[dev] fixed means (J):", {k: round(v, 3) for k, v in dev_means.items()}, "->", best_fix_name)

    cand = {}
    for per in (2.0, 4.0, 8.0):
        cand[f"MPPT_p{per}"] = (1, r_fix, [per, 0, 0])
    for vlo, vhi in ((0.3, 0.8), (0.5, 1.2), (0.8, 1.8)):
        cand[f"THR_{vlo}_{vhi}"] = (2, r_fix, [vlo, vhi, 5.0])
    for mg in (0.0, 0.05, 0.10):
        for dw in (2.0, 5.0, 10.0):
            cand[f"SCHED_m{mg}_d{dw}"] = (3, r_fix, [mg, dw, 0])
    dev_ad = run_set(dev_seeds, cand, table, P0)
    fixd = net(dev_fixed, best_fix_name)
    dev_scores = {k: float((net(dev_ad, k) - fixd).mean()) for k in cand}
    pick = {}
    for fam in ("MPPT", "THR", "SCHED"):
        ks = [k for k in cand if k.startswith(fam)]
        pick[fam] = max(ks, key=lambda k: dev_scores[k])
    print("[dev] scores (mean net J vs fixed):", {k: round(v, 3) for k, v in dev_scores.items()})
    print("[dev] frozen:", pick)

    final = {"FIXED": (0, r_fix, None)}
    for fam, k in pick.items():
        final[fam] = cand[k]
    final["ORACLE"] = (4, r_fix, None)
    frozen = {k: {"policy": v[0], "r0": int(v[1]), "params": v[2]} for k, v in final.items()}
    frozen["choices"] = pick; frozen["fixed_R"] = float(BANK[r_fix])
    json.dump(frozen, open("results/frozen_config.json", "w"), indent=1)

    # ---- Locked test set ----
    test_seeds = list(range(5000, 5060))
    test = run_set(test_seeds, final, table, P0)
    T = 300.0
    summ = {}
    Ef = net(test, "FIXED")
    for k in final:
        g = gross(test, k); n_ = net(test, k)
        d = n_ - Ef
        dg = g - gross(test, "FIXED")
        summ[k] = dict(
            mean_net_J=float(n_.mean()), mean_net_mW=float(n_.mean() / T * 1e3),
            mean_gross_J=float(g.mean()),
            d_net_mean_J=float(d.mean()), d_net_ci=paired_boot(d) if k != "FIXED" else (0, 0),
            d_net_median_J=float(np.median(d)), frac_improved=float((d > 0).mean()),
            rel_net_pct=float(d.mean() / Ef.mean() * 100),
            d_gross_mean_J=float(dg.mean()),
            breakeven_aux_mW=float(dg.mean() / T * 1e3) if k != "FIXED" else None,
            mean_switches=float(np.mean([r[k][2] for r in test])),
            worst_d_J=float(d.min()))
    json.dump(dict(summary=summ, n_test=len(test_seeds), T=T, P_AUX_mW=P_AUX * 1e3,
                   E_SW_uJ=E_SW * 1e6), open("results/test_summary.json", "w"), indent=1)
    np.savez("results/test_raw.npz",
             **{f"net_{k}": net(test, k) for k in final},
             **{f"gross_{k}": gross(test, k) for k in final},
             segs=np.array([r["segs"] for r in test]),
             maxdisp=np.array([r["maxdisp"] for r in test]))
    for k, v in summ.items():
        print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})

    # ---- Robustness: frozen policies on mismatched physics ----
    rob = {}
    variants = {
        "friction_x2": dict(c1=0.008, c2=0.004, tauc=0.008),
        "Ke_minus20": dict(Ke=0.038 * 20 * 0.8),
        "Vd_0.3": dict(Vd=0.3), "Vd_0.8": dict(Vd=0.8),
        "conv_eta_0.8": dict(eta=0.8),
    }
    rob_seeds = list(range(8000, 8030))
    for vn, ov in variants.items():
        pv, _ = default_params(**ov)
        res = run_set(rob_seeds, final, table, pv)
        Ef = net(res, "FIXED")
        rob[vn] = {k: dict(d_net_mean_J=float((net(res, k) - Ef).mean()),
                           ci=paired_boot(net(res, k) - Ef),
                           frac_improved=float(((net(res, k) - Ef) > 0).mean()),
                           rel_pct=float((net(res, k) - Ef).mean() / Ef.mean() * 100))
                   for k in final if k != "FIXED"}
        rob[vn]["FIXED_mean_net_mW"] = float(Ef.mean() / T * 1e3)
        print("[rob]", vn, {k: round(v["rel_pct"], 2) for k, v in rob[vn].items() if isinstance(v, dict)})
    json.dump(rob, open("results/robustness.json", "w"), indent=1)
    print(f"done in {time.time()-t0:.0f}s")
