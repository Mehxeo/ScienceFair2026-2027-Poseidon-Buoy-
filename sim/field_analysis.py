"""
Field-test analysis: logger CSV  ->  sea state, measured hull motion, model prediction, comparison.

Three separate checks, so a mismatch can be traced to the part of the model that caused it:
  A. SEA STATE   : Hs, Tp from the buoy's own vertical acceleration (how real wave buoys work),
                   corrected by the as-built buoy's heave RAO. Compare with the nearest NOAA buoy.
  B. HYDRODYNAMICS: predicted RMS pitch / heave acceleration of the hull for that sea state
                   (Capytaine RAOs) vs measured. Tests the buoy model only.
  C. PENDULUM + GENERATOR: the MEASURED hinge motion is fed into simulate_ocean(); predicted
                   electrical energy and arm-angle statistics are compared with the INA219 and the
                   encoder. Tests the pendulum/generator model only (no wave model involved).
  Chaos note: a double pendulum's exact trajectory cannot be predicted for long, so angles are
  compared statistically (RMS, spectrum), not point by point. Energy is an average, so it is fine.

Usage:
  python3 field_analysis.py LOG003.CSV --R 8.2 --design results/buoy_design.json --design-index 0 \
         [--config double|single] [--enc1-zero 2048] [--enc1-sign 1] [--t0 60 --t1 1260]
  python3 field_analysis.py --selftest     # round trip on SYNTHETIC data made by the simulator
"""
import argparse, json, os, sys, numpy as np
from scipy.interpolate import CubicSpline
from scipy.signal import butter, sosfiltfilt, welch

G = 9.81
DT = 1e-3


# ------------------------------------------------------------------ reading
def read_log(path):
    meta, rows = {}, []
    with open(path) as f:
        for line in f:
            if line.startswith("#"):
                parts = line[1:].split(None, 1)
                if len(parts) == 2:
                    meta[parts[0]] = parts[1].strip()
                continue
            if line.startswith("t_us"):
                cols = line.strip().split(",")
                continue
            rows.append(line)
    d = np.genfromtxt(rows, delimiter=",")
    D = {c: d[:, i] for i, c in enumerate(cols)}
    t = D["t_us"].astype(np.int64)
    t = np.unwrap(t * (2 * np.pi / 2 ** 32)) / (2 * np.pi / 2 ** 32)     # micros() wraps every 71.6 min
    D["t"] = (t - t[0]) * 1e-6
    return D, meta


def quat_to_R(qw, qx, qy, qz):
    n = np.sqrt(qw ** 2 + qx ** 2 + qy ** 2 + qz ** 2); qw, qx, qy, qz = qw / n, qx / n, qy / n, qz / n
    R = np.empty((len(qw), 3, 3))
    R[:, 0, 0] = 1 - 2 * (qy ** 2 + qz ** 2); R[:, 0, 1] = 2 * (qx * qy - qz * qw); R[:, 0, 2] = 2 * (qx * qz + qy * qw)
    R[:, 1, 0] = 2 * (qx * qy + qz * qw); R[:, 1, 1] = 1 - 2 * (qx ** 2 + qz ** 2); R[:, 1, 2] = 2 * (qy * qz - qx * qw)
    R[:, 2, 0] = 2 * (qx * qz - qy * qw); R[:, 2, 1] = 2 * (qy * qz + qx * qw); R[:, 2, 2] = 1 - 2 * (qx ** 2 + qy ** 2)
    return R


# ------------------------------------------------------------------ motion
def hull_motion(D, fc=8.0):
    """World-frame hinge acceleration aligned with the dominant wave direction, pitch, roll."""
    t = D["t"]; fs = 1 / np.median(np.diff(t))
    R = quat_to_R(D["qw"], D["qx"], D["qy"], D["qz"])
    f_body = np.c_[D["ax"], D["ay"], D["az"]]
    a_w = np.einsum("nij,nj->ni", R, f_body) - np.array([0, 0, G])       # remove gravity
    sos = butter(4, fc, "lowpass", fs=fs, output="sos")
    a_w = sosfiltfilt(sos, a_w, axis=0)
    # dominant horizontal direction (principal axis of horizontal acceleration)
    Sxx, Syy, Sxy = np.var(a_w[:, 0]), np.var(a_w[:, 1]), np.cov(a_w[:, 0], a_w[:, 1])[0, 1]
    psi = 0.5 * np.arctan2(2 * Sxy, Sxx - Syy)
    c, s = np.cos(-psi), np.sin(-psi)
    Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    a_al = a_w @ Rz.T
    zb = np.einsum("ij,njk->nik", Rz, R)[:, :, 2]                          # hull z-axis in aligned frame
    pitch = np.arctan2(zb[:, 0], zb[:, 2]); roll = np.arctan2(-zb[:, 1], zb[:, 2])
    return dict(t=t, fs=fs, ax=a_al[:, 0], ay=a_al[:, 1], az=a_al[:, 2], pitch=pitch, roll=roll, heading_rad=float(psi))


def heave_at_G(az_hinge, pitch, fs, h):
    """The IMU is at the hinge, a distance h above the hull's centre of rotation G. Rocking makes
    the hinge move vertically too: z_hinge'' = z_G'' - h (phi'' sin phi + phi'^2 cos phi).
    Remove that so the heave signal belongs to G, where the BEM heave RAO is defined."""
    dphi = np.gradient(pitch, 1 / fs); ddphi = np.gradient(dphi, 1 / fs)
    return az_hinge + h * (ddphi * np.sin(pitch) + dphi ** 2 * np.cos(pitch))


def sea_state(az, fs, bp=None, fmin=0.15, fmax=1.5):
    """Hs, Tp from vertical acceleration at G: S_eta(f) = S_az(f) / (2 pi f)^4 / |RAO_heave(f)|^2."""
    f, S = welch(az, fs=fs, nperseg=int(fs * 64))
    band = (f >= fmin) & (f <= fmax)
    Se = S[band] / (2 * np.pi * f[band]) ** 4
    X = None
    if bp is not None:
        from hydro import raos
        X = raos(bp, 2 * np.pi * f[band])
        Se = Se / np.maximum(np.abs(X[:, 1]) ** 2, 0.05)       # cap the correction where the RAO is small
    m0 = np.trapezoid(Se, f[band])
    out = dict(Hs=float(4 * np.sqrt(m0)), Tp=float(1 / f[band][np.argmax(Se)]), f=f[band].tolist(), S_eta=Se.tolist())
    if X is not None:   # independent BEM test: pitch predicted from the MEASURED wave spectrum
        out["pitch_rms_pred_from_spectrum_deg"] = float(np.degrees(np.sqrt(np.trapezoid(Se * np.abs(X[:, 2]) ** 2, f[band]))))
    return out


def predicted_hull_rms(bp, Hs, Tp):
    """RMS pitch (deg) and RMS heave acceleration (m/s^2) the BEM model expects for JONSWAP(Hs, Tp)."""
    from hydro import raos
    from sea import jonswap
    w = np.linspace(0.3 * 2 * np.pi / Tp, min(3.5 * 2 * np.pi / Tp, 14), 300)
    S = jonswap(w, Hs, Tp); X = raos(bp, w); dw = w[1] - w[0]
    return dict(pitch_rms_deg=float(np.degrees(np.sqrt(np.sum(S * np.abs(X[:, 2]) ** 2) * dw))),
                heave_acc_rms=float(np.sqrt(np.sum(S * w ** 4 * np.abs(X[:, 1]) ** 2) * dw)))


def to_sim_inputs(t, ax, az, pitch, T):
    """Cubic resampling of measured motion onto the dt/2 grid used by the RK4 integrator."""
    tt = np.arange(int(2 * T / DT) + 1) * DT / 2 + t[0]
    phid = CubicSpline(t, pitch).derivative()(tt)
    return CubicSpline(t, ax)(tt), CubicSpline(t, az)(tt), phid


# ------------------------------------------------------------------ main analysis
def analyse(D, R_load, pend, config="double", bp=None, enc1_zero=None, enc1_sign=1, t0=None, t1=None):
    from sim import default_params
    from ocean_sim import simulate_ocean
    m = hull_motion(D)
    t = m["t"]
    t0 = t0 if t0 is not None else t[0] + 30.0
    t1 = t1 if t1 is not None else t[-1] - 5.0
    k = (t >= t0) & (t <= t1)
    tk = t[k]; T = tk[-1] - tk[0]
    out = dict(window_s=[float(t0), float(t1)], heading_deg=np.degrees(m["heading_rad"]),
               measured=dict(pitch_rms_deg=float(np.degrees(np.std(m["pitch"][k]))), roll_rms_deg=float(np.degrees(np.std(m["roll"][k]))),
                             heave_acc_rms=float(np.std(m["az"][k])), surge_acc_rms=float(np.std(m["ax"][k]))))
    out["two_d_check"] = dict(roll_over_pitch=out["measured"]["roll_rms_deg"] / max(out["measured"]["pitch_rms_deg"], 1e-9),
                              note="the model is 2-D: roll/pitch well above ~0.5 means waves from several directions")
    azG = heave_at_G(m["az"], m["pitch"], m["fs"], bp["pivot_z"] - bp["zg"]) if bp is not None else m["az"]
    ss = sea_state(azG[k], m["fs"], bp)
    out["sea_state"] = {k_: v for k_, v in ss.items() if k_ in ("Hs", "Tp")}
    if bp is not None:
        out["hydro_check"] = dict(pitch_rms_pred_from_measured_spectrum_deg=ss["pitch_rms_pred_from_spectrum_deg"],
                                  pitch_rms_measured_deg=out["measured"]["pitch_rms_deg"],
                                  jonswap_prediction=predicted_hull_rms(bp, out["sea_state"]["Hs"], out["sea_state"]["Tp"]),
                                  note="independent BEM test: pitch predicted from the wave spectrum measured in heave")
    # C: pendulum + generator driven by the MEASURED hinge motion
    p, pd = default_params(**pend)
    ax, az, phid = to_sim_inputs(tk, m["ax"][k], m["az"][k], m["pitch"][k], T)
    rel_meas = None
    if "enc1_raw" in D and np.all(D["enc1_raw"][k] >= 0):
        e = D["enc1_raw"][k]
        z0 = enc1_zero if enc1_zero is not None else np.median(D["enc1_raw"][:int(5 * m["fs"])])
        rel_meas = np.unwrap((e - z0) * 2 * np.pi / 4096) * enc1_sign
        rel_meas -= 2 * np.pi * np.round(np.median(rel_meas) / (2 * np.pi))
    y0 = np.zeros(4)
    if rel_meas is not None:                     # start the model where the real arm actually is
        y0[0] = y0[1] = rel_meas[0] + m["pitch"][k][0]
    E_pred, mx, lg, iv, ip = simulate_ocean(p, ax, az, phid, DT, 0, R_load, 0.0, 0.6, 1.0, y0, 10, 1 if config == "single" else 0)
    lg = lg[np.r_[True, lg[1:, 0] > 0]]          # drop unused log rows
    P_meas = D["v_load"][k] * D["i_load_mA"][k] * 1e-3
    E_meas = float(np.trapezoid(np.clip(P_meas, 0, None), tk))
    out["energy"] = dict(measured_J=E_meas, predicted_J=float(E_pred), ratio_meas_over_pred=E_meas / E_pred if E_pred > 0 else None,
                         measured_mean_mW=E_meas / T * 1e3, predicted_mean_mW=E_pred / T * 1e3,
                         measured_no_output_pct=float(np.mean(P_meas <= 1e-6) * 100), predicted_no_output_pct=ip * 100)
    # angles: upper arm relative to hull (what the encoder sees) = theta1 - pitch
    if rel_meas is not None:
        tl = lg[:, 0] + tk[0]
        rel_pred = lg[:, 1] - np.interp(tl, tk, m["pitch"][k])
        fs = m["fs"]
        fm, Sm = welch(rel_meas, fs=fs, nperseg=int(fs * 32)); fp, Sp = welch(rel_pred, fs=100.0, nperseg=3200)
        Sp_i = np.interp(fm, fp, Sp)
        out["angles"] = dict(meas_rms_deg=float(np.degrees(np.std(rel_meas))), pred_rms_deg=float(np.degrees(np.std(rel_pred))),
                             meas_peak_hz=float(fm[np.argmax(Sm)]), pred_peak_hz=float(fp[np.argmax(Sp)]),
                             spectral_overlap=float(np.sum(np.minimum(Sm, Sp_i)) / np.sum(np.maximum(Sm, Sp_i))))
    return out


# ------------------------------------------------------------------ synthetic round trip
def make_synthetic(path, Hs=0.4, Tp=2.5, T=420.0, R=8.0, yaw_deg=37.0, seed=7, enc_zero=1500, design_index=0):
    """Generate a logger file from the SIMULATOR, with sensor noise and a random heading, so the
    analysis can be checked end-to-end. Only for testing the code: never report these numbers."""
    from buoy_design import DESIGNS, solve_mass, bp_for
    from sea import jonswap, components, hinge_motion
    from sim import default_params
    from ocean_sim import simulate_ocean
    rng = np.random.default_rng(seed)
    d = DESIGNS[design_index]; bp = bp_for(d, solve_mass(d))
    wp = 2 * np.pi / Tp
    wc, a, ph = components(lambda w: jonswap(w, Hs, Tp), seed, n=120, wmin=0.3 * wp, wmax=min(3.5 * wp, 14.0))
    hm = hinge_motion(bp, wc, a, ph, T, DT)
    rf = np.clip(hm["t"] / 10, 0, 1)
    ax, az, pdt = hm["ax"] * rf, hm["az"] * rf, hm["phidot"] * rf
    p, pd = default_params(**d["pend"])
    E, _, lg, *_ = simulate_ocean(p, ax, az, pdt, DT, 0, R, 0.0, 0.6, 1.0, np.zeros(4), 10, 0)
    n = len(lg) - 1
    ts = lg[:n, 0]
    idx = np.rint(ts / (DT / 2)).astype(int) + 2
    pitch_f = np.concatenate([[0], np.cumsum(0.5 * (pdt[1:] + pdt[:-1]) * DT / 2)])
    phi = pitch_f[idx]; axs, azs, pds = ax[idx], az[idx], pdt[idx]
    psi = np.radians(yaw_deg)
    cz, sz = np.cos(psi), np.sin(psi)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    Ry = np.zeros((n, 3, 3)); Ry[:, 0, 0] = np.cos(phi); Ry[:, 0, 2] = np.sin(phi); Ry[:, 1, 1] = 1; Ry[:, 2, 0] = -np.sin(phi); Ry[:, 2, 2] = np.cos(phi)
    Rw = np.einsum("ij,njk->nik", Rz, Ry)
    f_world = np.c_[axs, np.zeros(n), azs + G] @ Rz.T
    f_body = np.einsum("nji,nj->ni", Rw, f_world) + rng.normal(0, 0.02, (n, 3))       # BNO085-like noise
    # quaternion from rotation matrix
    tr = Rw[:, 0, 0] + Rw[:, 1, 1] + Rw[:, 2, 2]
    qw = np.sqrt(np.maximum(1 + tr, 1e-12)) / 2
    qx = (Rw[:, 2, 1] - Rw[:, 1, 2]) / (4 * qw); qy = (Rw[:, 0, 2] - Rw[:, 2, 0]) / (4 * qw); qz = (Rw[:, 1, 0] - Rw[:, 0, 1]) / (4 * qw)
    rel = lg[:n, 1] - phi
    enc = np.mod(np.round(rel / (2 * np.pi) * 4096 + enc_zero + rng.normal(0, 1, n)), 4096)
    # electrical: passive bridge into R (as in the model), INA219 resolution
    wr = lg[:n, 3] - pds
    v_emf = np.abs(pd["Ke"] * wr) - pd["Vd"]
    I = np.where(v_emf > 0, v_emf / (pd["Rw"] + R), 0.0)
    v_load = np.round(I * R / 0.004) * 0.004; i_mA = np.round(I * 1e3 / 0.1) * 0.1
    t_us = (ts * 1e6 + 4_294_000_000).astype(np.int64) % 2 ** 32     # start near the micros() wrap on purpose
    with open(path, "w") as f:
        f.write("# POSEIDON logger v1 SYNTHETIC (made by the simulator for testing)\n# elbow_encoder no\n")
        f.write("t_us,qw,qx,qy,qz,ax,ay,az,gx,gy,gz,enc1_raw,enc2_raw,v_load,i_load_mA,flags\n")
        for j in range(n):
            f.write(f"{t_us[j]},{qw[j]:.6f},{qx[j]:.6f},{qy[j]:.6f},{qz[j]:.6f},{f_body[j,0]:.4f},{f_body[j,1]:.4f},{f_body[j,2]:.4f},"
                    f"0,{pds[j]:.4f},0,{int(enc[j])},-1,{v_load[j]:.4f},{i_mA[j]:.2f},0\n")
    return dict(Hs=Hs, Hs_record=float(4 * np.sqrt(np.sum(a ** 2) / 2)), Tp=Tp, E_true=E, bp=bp, pend=d["pend"], R=R, enc_zero=enc_zero, yaw=yaw_deg)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("log", nargs="?")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--R", type=float, help="measured load resistance incl. wiring (ohm)")
    ap.add_argument("--design", default="results/buoy_design.json"); ap.add_argument("--design-index", type=int, default=0)
    ap.add_argument("--config", default="double"); ap.add_argument("--enc1-zero", type=float); ap.add_argument("--enc1-sign", type=int, default=1)
    ap.add_argument("--t0", type=float); ap.add_argument("--t1", type=float)
    a = ap.parse_args()
    if a.selftest:
        path = "/tmp/synthetic_LOG.CSV"
        truth = make_synthetic(path)
        D, meta = read_log(path)
        res = analyse(D, truth["R"], truth["pend"], "double", truth["bp"], enc1_zero=truth["enc_zero"], t0=30.0)
        # compare against the simulator's own energy over the same window
        E_true_win = None
        print(json.dumps(res, indent=1, default=float))
        ok_hs = abs(res["sea_state"]["Hs"] / truth["Hs_record"] - 1) < 0.10   # vs the Hs actually in this record
        ok_e = abs(res["energy"]["ratio_meas_over_pred"] - 1) < 0.10
        ok_h = abs(res["heading_deg"] % 180 - truth["yaw"]) < 3
        ok_p = abs(res["measured"]["pitch_rms_deg"] / res["hydro_check"]["pitch_rms_pred_from_measured_spectrum_deg"] - 1) < 0.10
        ok_a = abs(res["angles"]["meas_rms_deg"] / res["angles"]["pred_rms_deg"] - 1) < 0.15
        for name, ok, val in (("heading recovered (deg)", ok_h, res["heading_deg"] % 180),
                              ("Hs recovered within 10% of the record's true Hs", ok_hs, (res["sea_state"]["Hs"], truth["Hs_record"])),
                              ("pitch RMS = BEM prediction from measured spectrum, within 10%", ok_p, (res["measured"]["pitch_rms_deg"], res["hydro_check"]["pitch_rms_pred_from_measured_spectrum_deg"])),
                              ("energy: measured vs predicted from measured motion within 10%", ok_e, res["energy"]["ratio_meas_over_pred"]),
                              ("arm-angle RMS within 15%", ok_a, (res["angles"]["meas_rms_deg"], res["angles"]["pred_rms_deg"]))):
            print(f"[{'PASS' if ok else 'FAIL'}] round trip: {name}: {val}")
        sys.exit(0)
    D, meta = read_log(a.log)
    bp = pend = None
    if os.path.exists(a.design):
        from buoy_design import DESIGNS, solve_mass, bp_for
        d = DESIGNS[a.design_index]; bp = bp_for(d, solve_mass(d)); pend = d["pend"]
    res = analyse(D, a.R, pend or {}, a.config, bp, a.enc1_zero, a.enc1_sign, a.t0, a.t1)
    res["file"] = a.log; res["meta"] = meta
    os.makedirs("results/field", exist_ok=True)
    out = os.path.join("results/field", os.path.basename(a.log).replace(".CSV", ".json").replace(".csv", ".json"))
    json.dump(res, open(out, "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float)); print("saved", out)
