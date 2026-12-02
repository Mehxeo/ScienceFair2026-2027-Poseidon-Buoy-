import json, numpy as np
from multiprocessing import Pool
from sim import default_params, simulate
from experiments import draw_sequence, DT, paired_boot, z3, zb, zg, zo
from reactive import sim_r, IMAX
def job(a):
    seed, vd_pass = a
    pv,_ = default_params(Vd=vd_pass)
    p0,_ = default_params()
    segs, acc, disp = draw_sequence(seed)
    best=-1
    for R in (8.,16.,32.):
        e,*_ = simulate(pv, acc, DT, np.array([R]), 0,0,np.zeros(3),z3,zb,zg,zo,0.5,4.0,np.zeros(4),0.,0.,1000)
        best=max(best,e) if R!=16. else max(best,e)
        if R==16.: e16=e
    out={"pass16":e16}
    for eta in (0.85,0.7,0.55):
        out[eta]=sim_r(p0, acc, DT, np.array([0.04]), np.array([0.0]), 10**9, IMAX, eta)[0]
    return out
res={}
for vd in (0.5,0.3):
    with Pool(2) as pool:
        r=pool.map(job,[(s,vd) for s in range(5000,5030)])
    base=np.array([x["pass16"] for x in r])
    for eta in (0.85,0.7,0.55):
        for aux in (0.3e-3,1.0e-3):
            e=np.array([x[eta] for x in r])-aux*300
            d=e-base
            res[f"Vd{vd}_eta{eta}_aux{aux*1e3:.1f}mW"]=dict(rel_pct=round(float(d.mean()/base.mean()*100),1),ci_J=[round(v,3) for v in paired_boot(d)],frac=float((d>0).mean()))
    res[f"Vd{vd}_passive_mean_mW"]=float(base.mean()/300*1e3)
json.dump(res,open("results/reactive_sensitivity.json","w"),indent=1)
print(json.dumps(res,indent=1))
