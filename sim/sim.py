"""
POSEIDON CONTROL - pilot simulator
Double pendulum on a horizontally driven base, generator at the upper hinge
(through a gear/belt ratio N), bridge rectifier, switchable/emulated load R.

All parameters are PLACEHOLDERS for a hypothetical bench rig. Replace with
measured values from your own prototype before drawing any conclusion.

State: y = [th1, th2, w1, w2]  (absolute angles from downward vertical)
Input: a_b(t) = horizontal base acceleration (m/s^2)
"""
import numpy as np
from numba import njit

G = 9.81

# ----------------------------------------------------------------------------
# Parameters (index map for the numba-friendly float array)
# ----------------------------------------------------------------------------
P_NAMES = ["m1", "m2", "l1", "l2", "J1", "c1", "c2", "tauc", "epsw",
           "Ke", "Rw", "Vd", "eta"]
IDX = {n: i for i, n in enumerate(P_NAMES)}


RAW_KEYS = ("N", "Ke_motor", "Jrotor")       # measurable raw quantities that derive J1 and Ke


def params_file():
    """Measured hardware values live in data/rig_params.json (or the file named by the
    POSEIDON_PARAMS environment variable; POSEIDON_PARAMS=none forces the placeholders)."""
    import os
    env = os.environ.get("POSEIDON_PARAMS")
    if env:
        return None if env.lower() == "none" else env
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "rig_params.json")


def load_measured():
    """Read measured values. Each entry is a number or {"value": x, "sd": ..., "unit": ..., "how": ...}.
    Unknown names are an ERROR (catches typos like "m_1"); values must be finite and >= 0."""
    import json, os, math
    path = params_file()
    if not path or not os.path.exists(path):
        return {}
    raw = json.load(open(path))
    out = {}
    for k, v in raw.items():
        if k.startswith("_"):                       # "_comment", "_date", ... are allowed notes
            continue
        if k not in P_NAMES and k not in RAW_KEYS:
            raise KeyError(f"{path}: unknown parameter '{k}'. Allowed: {list(P_NAMES) + list(RAW_KEYS)}")
        val = float(v["value"] if isinstance(v, dict) else v)
        if not math.isfinite(val) or val < 0:
            raise ValueError(f"{path}: parameter '{k}' = {val} is not a valid non-negative number")
        if val == 0 and k in ("m1", "m2", "l1", "l2", "N", "Ke_motor", "Ke", "Rw", "Jrotor", "J1"):
            raise ValueError(f"{path}: '{k}' is 0 - fill in the measured value or delete the line (template left unfilled?)")
        out[k] = val
    return out


def param_source():
    m = load_measured()
    return ("MEASURED: " + ", ".join(sorted(m))) if m else "PLACEHOLDER (no data/rig_params.json)"


def default_params(**over):
    """Placeholders, then measured values from data/rig_params.json, then explicit overrides
    passed in code (e.g. a Vd sensitivity case or the drum buoy's mini pendulum)."""
    meas = load_measured()
    N = meas.get("N", 20.0)                     # gear ratio, pendulum hinge -> motor shaft
    Ke_motor = meas.get("Ke_motor", 0.038)      # V/(rad/s) small 12 V brushed DC motor (placeholder)
    Jrotor = meas.get("Jrotor", 3.0e-6)         # kg m^2 motor rotor (placeholder)
    p = dict(
        m1=0.35, m2=0.25,         # kg  (point masses at link ends)
        l1=0.25, l2=0.20,         # m
        J1=Jrotor * N ** 2,       # reflected rotor inertia at hinge 1
        c1=0.004, c2=0.002,       # N m s/rad viscous (hinge 1 abs, hinge 2 relative)
        tauc=0.004,               # N m Coulomb friction (gear + bearings) at hinge 1
        epsw=0.05,                # rad/s smoothing of Coulomb term
        Ke=Ke_motor * N,          # V/(rad/s) referred to pendulum hinge (Kt = Ke in SI)
        Rw=4.0,                   # ohm winding
        Vd=0.5,                   # V total bridge drop (2 Schottky)
        eta=1.0,                  # converter efficiency (1.0 = resistor bank)
    )
    p.update({k: v for k, v in meas.items() if k in P_NAMES})
    p.update(over)
    return np.array([p[n] for n in P_NAMES], dtype=np.float64), p


# ----------------------------------------------------------------------------
# Dynamics
# ----------------------------------------------------------------------------
@njit(cache=True)
def gen_current(w1, R, p):
    if R <= 0.0 or R > 1e8:
        return 0.0
    e = abs(p[9] * w1)
    v = e - p[11]
    if v <= 0.0:
        return 0.0
    return v / (p[10] + R)


@njit(cache=True)
def deriv(y, a_b, R, p, out):
    th1, th2, w1, w2 = y[0], y[1], y[2], y[3]
    m1, m2, l1, l2, J1 = p[0], p[1], p[2], p[3], p[4]
    c1, c2, tauc, epsw, Ke = p[5], p[6], p[7], p[8], p[9]
    I = gen_current(w1, R, p)
    sgn = 1.0 if w1 >= 0.0 else -1.0
    tau_gen = Ke * I * sgn                       # opposes w1
    tau_f1 = c1 * w1 + tauc * np.tanh(w1 / epsw)
    tau_f2 = c2 * (w2 - w1)                      # relative joint damping
    d = th1 - th2
    cd, sd = np.cos(d), np.sin(d)
    M11 = (m1 + m2) * l1 * l1 + J1
    M12 = m2 * l1 * l2 * cd
    M22 = m2 * l2 * l2
    f1 = (-m2 * l1 * l2 * sd * w2 * w2 - (m1 + m2) * G * l1 * np.sin(th1)
          - (m1 + m2) * l1 * np.cos(th1) * a_b - tau_f1 + tau_f2 - tau_gen)
    f2 = (m2 * l1 * l2 * sd * w1 * w1 - m2 * G * l2 * np.sin(th2)
          - m2 * l2 * np.cos(th2) * a_b - tau_f2)
    det = M11 * M22 - M12 * M12
    out[0] = w1
    out[1] = w2
    out[2] = (M22 * f1 - M12 * f2) / det
    out[3] = (-M12 * f1 + M11 * f2) / det


@njit(cache=True)
def rk4_step(y, a0, am, a1, R, p, dt, k1, k2, k3, k4, tmp):
    deriv(y, a0, R, p, k1)
    for i in range(4):
        tmp[i] = y[i] + 0.5 * dt * k1[i]
    deriv(tmp, am, R, p, k2)
    for i in range(4):
        tmp[i] = y[i] + 0.5 * dt * k2[i]
    deriv(tmp, am, R, p, k3)
    for i in range(4):
        tmp[i] = y[i] + dt * k3[i]
    deriv(tmp, a1, R, p, k4)
    for i in range(4):
        y[i] += dt / 6.0 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i])


@njit(cache=True)
def mech_energy(y, p):
    th1, th2, w1, w2 = y[0], y[1], y[2], y[3]
    m1, m2, l1, l2, J1 = p[0], p[1], p[2], p[3], p[4]
    T = (0.5 * ((m1 + m2) * l1 * l1 + J1) * w1 * w1 + 0.5 * m2 * l2 * l2 * w2 * w2
         + m2 * l1 * l2 * np.cos(th1 - th2) * w1 * w2)
    V = -(m1 + m2) * G * l1 * np.cos(th1) - m2 * G * l2 * np.cos(th2)
    return T + V


# ----------------------------------------------------------------------------
# Closed-loop simulation with controller in the loop
# policy codes: 0 FIXED, 1 MPPT (P&O), 2 THRESHOLD, 3 SCHED (COAST-lite), 4 ORACLE
# ----------------------------------------------------------------------------
@njit(cache=True)
def simulate(p, acc, dt, bank, policy, r0, pol_f, table_feat, table_best,
             table_gain, oracle_idx, ctrl_dt, win, y0, p_aux, e_switch,
             log_every):
    """
    acc: base acceleration sampled at dt/2 (len = 2*nsteps+1)
    bank: available load resistances (ohm), r0: starting index
    pol_f: float policy params
       MPPT:   [period_s, -, -]
       THRESH: [Vlo, Vhi, dwell_s]
       SCHED:  [margin_frac, dwell_s, -]
    table_feat[cell, r, 2] features (pulse_rate, mean_power) observed under R=bank[r]
    table_best[cell] best bank index;  table_gain[cell, r] = E(best)/E(r) - 1
    oracle_idx[k]: best bank index for the true regime at control step k (ORACLE)
    Returns: E_load, E_aux, n_switch, log array
    """
    nsteps = (acc.shape[0] - 1) // 2
    y = y0.copy()
    k1 = np.zeros(4); k2 = np.zeros(4); k3 = np.zeros(4); k4 = np.zeros(4)
    tmp = np.zeros(4)
    ridx = r0
    R = bank[ridx]
    E_load = 0.0
    E_aux = 0.0
    nsw = 0
    ctrl_every = int(round(ctrl_dt / dt))
    win_steps = int(round(win / dt))
    # rolling window accumulators (block-based: reset each ctrl period, keep history)
    nhist = max(1, win_steps // ctrl_every)
    hist_E = np.zeros(nhist)
    hist_V2 = np.zeros(nhist)
    hist_pulse = np.zeros(nhist)
    hptr = 0
    blk_E = 0.0; blk_V2 = 0.0; blk_pulse = 0.0
    was_on = False
    last_switch_t = -1e9
    # MPPT state
    mppt_prev = -1.0
    mppt_dir = 1
    mppt_acc = 0.0
    mppt_t = 0.0
    nlog = nsteps // log_every + 1
    log = np.zeros((nlog, 6))  # t, th1, th2, R, P_load, cumE
    li = 0
    kctrl = 0
    for n in range(nsteps):
        t = n * dt
        if policy == 5 or policy == 6:
            # intra-cycle state-dependent switching (analog comparator on |emf|)
            # 5: low R (strong braking) when |w1| > w_th ; 6: the reverse
            fast = abs(y[2]) > pol_f[0]
            if policy == 6:
                fast = not fast
            Rn = pol_f[1] if fast else pol_f[2]
            if Rn != R:
                R = Rn
                nsw += 1
                E_aux += e_switch
        I = gen_current(y[2], R, p)
        P = p[12] * I * I * R
        rk4_step(y, acc[2 * n], acc[2 * n + 1], acc[2 * n + 2], R, p, dt,
                 k1, k2, k3, k4, tmp)
        I2 = gen_current(y[2], R, p)
        P2 = p[12] * I2 * I2 * R
        dE = 0.5 * (P + P2) * dt
        E_load += dE
        blk_E += dE
        V = I2 * R
        blk_V2 += V * V * dt
        on = I2 > 0.0
        if on and not was_on:
            blk_pulse += 1.0
        was_on = on
        if policy != 0:
            E_aux += p_aux * dt
        if n % log_every == 0 and li < nlog:
            log[li, 0] = t; log[li, 1] = y[0]; log[li, 2] = y[1]
            log[li, 3] = R; log[li, 4] = P2; log[li, 5] = E_load
            li += 1
        # ---------------- controller tick -----------------------------------
        if (n + 1) % ctrl_every == 0:
            tnow = (n + 1) * dt
            hist_E[hptr] = blk_E; hist_V2[hptr] = blk_V2; hist_pulse[hptr] = blk_pulse
            hptr = (hptr + 1) % nhist
            blk_E = 0.0; blk_V2 = 0.0; blk_pulse = 0.0
            filled = (kctrl + 1) >= nhist
            Tw = nhist * ctrl_dt
            Pm = hist_E.sum() / Tw
            Vrms = np.sqrt(hist_V2.sum() / Tw)
            prate = hist_pulse.sum() / Tw
            new = ridx
            if policy == 1:  # MPPT perturb & observe on the discrete bank
                mppt_acc += blk_E  # (block already reset; use hist instead)
                mppt_t += ctrl_dt
                if mppt_t + 1e-9 >= pol_f[0]:
                    # average power over the last period
                    nb = int(round(pol_f[0] / ctrl_dt))
                    s = 0.0
                    for j in range(nb):
                        s += hist_E[(hptr - 1 - j) % nhist]
                    Pp = s / pol_f[0]
                    if mppt_prev >= 0.0 and Pp < mppt_prev:
                        mppt_dir = -mppt_dir
                    mppt_prev = Pp
                    cand = ridx + mppt_dir
                    if cand < 0 or cand >= bank.shape[0]:
                        mppt_dir = -mppt_dir
                        cand = ridx + mppt_dir
                    new = cand
                    mppt_t = 0.0
            elif policy == 2 and filled:  # threshold heuristic on RMS voltage
                if tnow - last_switch_t >= pol_f[2]:
                    if Vrms > pol_f[1]:
                        new = max(ridx - 1, 0)          # lower R = more braking
                    elif Vrms < pol_f[0]:
                        new = min(ridx + 1, bank.shape[0] - 1)
            elif policy == 3 and filled:  # COAST-lite: causal regime observer
                if tnow - last_switch_t >= pol_f[1]:
                    best_c = -1
                    best_d = 1e18
                    for c in range(table_feat.shape[0]):
                        f0 = table_feat[c, ridx, 0]
                        f1v = table_feat[c, ridx, 1]
                        if f1v <= 0.0:
                            continue
                        d0 = (prate - f0) / 0.5
                        d1 = (np.log(max(Pm, 1e-9)) - np.log(f1v)) / 0.35
                        dd = d0 * d0 + d1 * d1
                        if dd < best_d:
                            best_d = dd; best_c = c
                    if best_c >= 0:
                        b = table_best[best_c]
                        gain = table_gain[best_c, ridx]   # predicted rel. gain
                        exp_gain_J = gain * Pm * pol_f[1]  # over one dwell period
                        if gain > pol_f[0] and exp_gain_J > e_switch:
                            new = b
            elif policy == 4:  # acausal oracle (diagnostic bound only)
                if kctrl < oracle_idx.shape[0]:
                    new = oracle_idx[kctrl]
            if new != ridx:
                ridx = new
                R = bank[ridx]
                nsw += 1
                E_aux += e_switch
                last_switch_t = tnow
            kctrl += 1
    return E_load, E_aux, nsw, log


# ----------------------------------------------------------------------------
# Excitation: JONSWAP-shaped, frequency-scaled to the bench rig
# ----------------------------------------------------------------------------
def jonswap_S(f, fp, gamma=3.3):
    f = np.asarray(f)
    sig = np.where(f <= fp, 0.07, 0.09)
    r = np.exp(-((f - fp) ** 2) / (2 * sig ** 2 * fp ** 2))
    S = f ** -5.0 * np.exp(-1.25 * (fp / f) ** 4) * gamma ** r
    return S


def make_excitation(rng, T, dt, segments, nfreq=160, xfade=10.0,
                    fmin=0.15, fmax=3.0):
    """
    segments: list of (fp_Hz, sigma_x_m) - each segment lasts T/len(segments).
    Returns base acceleration sampled at dt/2 and the base displacement.
    Displacement spectrum ~ JONSWAP, scaled so std(x) = sigma_x.
    """
    t = np.arange(0, 2 * int(round(T / dt)) + 1) * (dt / 2)
    nseg = len(segments)
    Ts = T / nseg
    acc = np.zeros_like(t)
    disp = np.zeros_like(t)
    for s, (fp, sx) in enumerate(segments):
        f = np.linspace(fmin, fmax, nfreq)
        df = f[1] - f[0]
        S = jonswap_S(f, fp)
        amp = np.sqrt(2 * S * df)
        amp *= sx / np.sqrt(0.5 * np.sum(amp ** 2))
        ph = rng.uniform(0, 2 * np.pi, nfreq)
        fj = f + rng.uniform(-0.5, 0.5, nfreq) * df  # de-periodize
        w = 2 * np.pi * fj
        # smooth window for this segment
        t0, t1 = s * Ts, (s + 1) * Ts
        lo = 0.5 * (1 + np.tanh((t - t0) / (xfade / 4))) if s > 0 else np.ones_like(t)
        hi = 0.5 * (1 - np.tanh((t - t1) / (xfade / 4))) if s < nseg - 1 else np.ones_like(t)
        wnd = lo * hi
        x = np.zeros_like(t); a = np.zeros_like(t)
        for k in range(nfreq):
            c = np.cos(w[k] * t + ph[k])
            x += amp[k] * c
            a += -amp[k] * w[k] ** 2 * c
        disp += wnd * x
        acc += wnd * a
    # 5 s ramp-in so the run starts at rest
    ramp = np.clip(t / 5.0, 0, 1)
    return acc * ramp, disp * ramp, t
