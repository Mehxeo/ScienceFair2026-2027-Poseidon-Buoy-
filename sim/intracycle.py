"""Experiment 2: intra-cycle (within-swing) state-dependent load switching.
Analog comparator implementation assumed: aux power P_COMP, switch energy E_SW_FAST."""
import json, numpy as np
from multiprocessing import Pool
from sim import default_params, simulate
from experiments import draw_sequence, DT, paired_boot, z3, zb, zg, zo

P0, _ = default_params()
P_COMP = 10e-6       # W  micropower comparator + gate drive (placeholder; measure!)
E_SW_FAST = 0.05e-6  # J per MOSFET transition (placeholder)


def job(args):
    seed, cfgs, pvec = args
    segs, acc, disp = draw_sequence(seed)
    out = {}
    e, _, _, _ = simulate(pvec, acc, DT, np.array([16.0]), 0, 0, np.zeros(3), z3, zb, zg, zo,
                          0.5, 4.0, np.zeros(4), 0.0, 0.0, 1000)
    out["FIXED"] = (e, 0.0, 0)
    for name, (pol, f) in cfgs.items():
        e, ea, ns, _ = simulate(pvec, acc, DT, np.array([16.0]), pol, 0, np.array(f), z3, zb,
                                zg, zo, 0.5, 4.0, np.zeros(4), P_COMP, E_SW_FAST, 1000)
        out[name] = (e, ea, ns)
    return out


def run(seeds, cfgs, pvec=P0):
    with Pool(2) as pool:
        return pool.map(job, [(s, cfgs, pvec) for s in seeds])


def d_net(res, k):
    return np.array([(r[k][0] - r[k][1]) - r["FIXED"][0] for r in res])


if __name__ == "__main__":
    cfgs = {}
    for pol in (5, 6):
        for wth in (0.5, 1.0, 1.5, 2.0, 3.0):
            for rlo, rhi in ((8, 32), (8, 64), (4, 32), (16, 64), (16, 1e9)):
                cfgs[f"P{pol}_w{wth}_{rlo}_{int(min(rhi,1e4))}"] = (pol, [wth, rlo, rhi])
    dev = run(list(range(100, 130)), cfgs)
    Ef = np.mean([r["FIXED"][0] for r in dev])
    sc = {k: float(d_net(dev, k).mean()) for k in cfgs}
    top = sorted(sc, key=sc.get, reverse=True)[:6]
    print("[dev] fixed mean J", round(Ef, 4))
    for k in top:
        print("  ", k, round(sc[k], 4), f"{sc[k]/Ef*100:.2f}%")
    best = top[0]
    test = run(list(range(5000, 5060)), {best: cfgs[best]})
    d = d_net(test, best)
    Eft = np.mean([r["FIXED"][0] for r in test])
    res = dict(best=best, cfg=cfgs[best], dev_top={k: sc[k] for k in top},
               test_d_mean_J=float(d.mean()), test_ci=paired_boot(d),
               test_rel_pct=float(d.mean() / Eft * 100), frac_improved=float((d > 0).mean()),
               mean_switches=float(np.mean([r[best][2] for r in test])),
               aux_J=float(np.mean([r[best][1] for r in test])))
    # robustness of the frozen intra-cycle policy
    rob = {}
    for vn, ov in {"friction_x2": dict(c1=0.008, c2=0.004, tauc=0.008),
                   "Ke_minus20": dict(Ke=0.038 * 20 * 0.8), "Vd_0.3": dict(Vd=0.3),
                   "Vd_0.8": dict(Vd=0.8)}.items():
        pv, _ = default_params(**ov)
        rr = run(list(range(8000, 8030)), {best: cfgs[best]}, pv)
        dd = d_net(rr, best)
        rob[vn] = dict(rel_pct=float(dd.mean() / np.mean([r["FIXED"][0] for r in rr]) * 100),
                       ci=paired_boot(dd))
    res["robustness"] = rob
    json.dump(res, open("results/intracycle.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
