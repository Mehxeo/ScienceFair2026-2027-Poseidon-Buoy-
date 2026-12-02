"""Checks for measured-parameter loading (data/rig_params.json).
P1 no file -> the placeholder numbers exactly. P2 a file holding the SAME numbers -> identical
simulation energy (loading changes nothing by itself). P3 measured values are used and Ke/J1
are re-derived from N, Ke_motor, Jrotor. P4 a typo in a name is an error, not silently ignored.
P5 code overrides (e.g. Vd sensitivity) still win over the file."""
import json, os, tempfile, numpy as np
res = {}
os.environ["POSEIDON_PARAMS"] = "none"
import sim
from ocean_sim import simulate_ocean
p0, d0 = sim.default_params()
res["P1 no params file -> placeholders, source says PLACEHOLDER"] = (np.isclose(d0["Ke"], 0.038 * 20) and sim.param_source().startswith("PLACEHOLDER"), d0["Ke"])
tmp = tempfile.mkdtemp()
f = os.path.join(tmp, "rig_params.json")
json.dump({"_comment": "same numbers as placeholders", **{k: {"value": d0[k], "sd": 0, "unit": "", "how": "test"} for k in sim.P_NAMES}}, open(f, "w"))
os.environ["POSEIDON_PARAMS"] = f
p1, d1 = sim.default_params()
t = np.arange(2 * 20000 + 1) * 5e-4
ax = 0.8 * np.sin(2 * np.pi * 0.8 * t); z = np.zeros_like(ax)
E0 = simulate_ocean(p0, ax, z, z, 1e-3, 0, 8.0, 0.0, 0.6, 1.0, np.zeros(4), 10 ** 7, 0)[0]
E1 = simulate_ocean(p1, ax, z, z, 1e-3, 0, 8.0, 0.0, 0.6, 1.0, np.zeros(4), 10 ** 7, 0)[0]
res["P2 file with identical numbers -> identical energy"] = (E0 == E1 and sim.param_source().startswith("MEASURED"), (E0, E1))
json.dump({"m1": 0.41, "N": 18.4, "Ke_motor": 0.04, "Jrotor": 2.5e-6}, open(f, "w"))
p2, d2 = sim.default_params()
res["P3 measured values used; Ke and J1 derived from N, Ke_motor, Jrotor"] = (d2["m1"] == 0.41 and np.isclose(d2["Ke"], 0.04 * 18.4) and np.isclose(d2["J1"], 2.5e-6 * 18.4 ** 2), (d2["m1"], d2["Ke"], d2["J1"]))
json.dump({"m_1": 0.41}, open(f, "w"))
try:
    sim.default_params(); ok = False
except KeyError:
    ok = True
res["P4 misspelled parameter name raises an error"] = (ok, ok)
json.dump({"Vd": 0.42}, open(f, "w"))
res["P5 explicit code override beats the file"] = (sim.default_params(Vd=0.3)[1]["Vd"] == 0.3 and sim.default_params()[1]["Vd"] == 0.42, "ok")
fails = 0
for k, (ok, v) in res.items():
    print(f"[{'PASS' if ok else 'FAIL'}] {k}: {v}"); fails += not ok
raise SystemExit(fails)
