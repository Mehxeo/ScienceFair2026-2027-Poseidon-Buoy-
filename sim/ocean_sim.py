"""
Ocean mode, part 3: the double pendulum riding inside the buoy.

Equations: same Lagrangian as sim.py, but the hinge now accelerates in BOTH x and z,
so gravity is replaced by (g + a_z) and the base term by a_x. The generator stator is
fixed to the buoy, so generator speed and hinge-1 friction use the RELATIVE speed
w_rel = w1 - dphi/dt (dphi/dt = buoy pitch rate). With a_z = 0 and dphi = 0 this
reduces exactly to the bench model in sim.py (checked in tests_ocean.py).

Interfaces:
  mode 0  PASSIVE: diode bridge (drop Vd) + resistor R, energy = I^2 R
  mode 1  ACTIVE : converter commands torque -c*w_rel (current-limited), bus power
                   = eta*Pe if Pe > 0 else Pe/eta, Pe = tau*w_rel - I^2 Rw
Parameters p: same array layout as sim.default_params().

Configurations (`single`):
  0  DOUBLE pendulum (elbow joint free)
  1  SINGLE pendulum = the SAME hardware with the elbow joint pinned (rigid link, masses at
     l1 and l1+l2). Same masses, same generator, same total length, so the only change is
     the extra degree of freedom. This is the control used last year, made exactly fair.

Extra outputs (for continuity with the 2026 metrics):
  inactive_v : fraction of time generator EMF |Ke*w_rel| < V_TH (0.05 V, last year's rule)
  inactive_p : fraction of time delivered electrical power <= 0 (nothing reaches load/bus)
"""
import numpy as np
from numba import njit
from sim import G

V_TH = 0.05


@njit(cache=True)
def _torques(w1, w2, phid, mode, R, c, imax, p):
    c1, c2, tauc, epsw, Ke, Rw, Vd = p[5], p[6], p[7], p[8], p[9], p[10], p[11]
    wr = w1 - phid
    tau_f1 = c1 * wr + tauc * np.tanh(wr / epsw)
    if mode == 0:
        I = 0.0
        if R > 0.0:
            v = abs(Ke * wr) - Vd
            if v > 0.0:
                I = v / (Rw + R)
        tau_g = Ke * I * (1.0 if wr >= 0.0 else -1.0)
    else:
        tau_g = c * wr
        tmax = Ke * imax
        if tau_g > tmax:
            tau_g = tmax
        if tau_g < -tmax:
            tau_g = -tmax
    return tau_f1 + tau_g, wr


@njit(cache=True)
def _deriv(y, ax, az, phid, mode, R, c, imax, p, single, out):
    th1, th2, w1, w2 = y[0], y[1], y[2], y[3]
    m1, m2, l1, l2, J1, c2 = p[0], p[1], p[2], p[3], p[4], p[6]
    tau1, wr = _torques(w1, w2, phid, mode, R, c, imax, p)
    if single == 1:
        # rigid link: I = m1 l1^2 + m2 (l1+l2)^2 + J1, first moment S = m1 l1 + m2 (l1+l2)
        L2 = l1 + l2
        I = m1 * l1 * l1 + m2 * L2 * L2 + J1
        S = m1 * l1 + m2 * L2
        acc = (-S * (G + az) * np.sin(th1) - S * np.cos(th1) * ax - tau1) / I
        out[0] = w1; out[1] = w1; out[2] = acc; out[3] = acc
        return
    tau_f2 = c2 * (w2 - w1)
    ge = G + az
    d = th1 - th2
    cd, sd = np.cos(d), np.sin(d)
    M11 = (m1 + m2) * l1 * l1 + J1
    M12 = m2 * l1 * l2 * cd
    M22 = m2 * l2 * l2
    f1 = (-m2 * l1 * l2 * sd * w2 * w2 - (m1 + m2) * ge * l1 * np.sin(th1)
          - (m1 + m2) * l1 * np.cos(th1) * ax - tau1 + tau_f2)
    f2 = (m2 * l1 * l2 * sd * w1 * w1 - m2 * ge * l2 * np.sin(th2)
          - m2 * l2 * np.cos(th2) * ax - tau_f2)
    det = M11 * M22 - M12 * M12
    out[0] = w1
    out[1] = w2
    out[2] = (M22 * f1 - M12 * f2) / det
    out[3] = (-M12 * f1 + M11 * f2) / det


@njit(cache=True)
def _power(y, phid, mode, R, c, imax, eta, p):
    Ke, Rw, Vd = p[9], p[10], p[11]
    wr = y[2] - phid
    if mode == 0:
        if R <= 0.0:
            return 0.0
        v = abs(Ke * wr) - Vd
        if v <= 0.0:
            return 0.0
        I = v / (Rw + R)
        return I * I * R
    tau = c * wr
    tmax = Ke * imax
    if tau > tmax:
        tau = tmax
    if tau < -tmax:
        tau = -tmax
    I = abs(tau) / Ke
    Pe = tau * wr - I * I * Rw
    return eta * Pe if Pe > 0.0 else Pe / eta


@njit(cache=True)
def simulate_ocean(p, ax, az, phid, dt, mode, R, c, imax, eta, y0, log_every, single=0):
    n = (ax.shape[0] - 1) // 2
    y = y0.copy()
    if single == 1:
        y[1] = y[0]; y[3] = y[2]
    Ke = p[9]
    n_inv = 0
    n_off = 0
    k1 = np.zeros(4); k2 = np.zeros(4); k3 = np.zeros(4); k4 = np.zeros(4); tmp = np.zeros(4)
    E = 0.0
    nlog = n // log_every + 1
    log = np.zeros((nlog, 7))     # t, th1, th2, w1, w2, power, cumulative energy
    li = 0
    maxrel = 0.0      # max |theta1| (absolute upper-arm angle)
    for i in range(n):
        P1 = _power(y, phid[2 * i], mode, R, c, imax, eta, p)
        _deriv(y, ax[2 * i], az[2 * i], phid[2 * i], mode, R, c, imax, p, single, k1)
        for q in range(4):
            tmp[q] = y[q] + 0.5 * dt * k1[q]
        _deriv(tmp, ax[2 * i + 1], az[2 * i + 1], phid[2 * i + 1], mode, R, c, imax, p, single, k2)
        for q in range(4):
            tmp[q] = y[q] + 0.5 * dt * k2[q]
        _deriv(tmp, ax[2 * i + 1], az[2 * i + 1], phid[2 * i + 1], mode, R, c, imax, p, single, k3)
        for q in range(4):
            tmp[q] = y[q] + dt * k3[q]
        _deriv(tmp, ax[2 * i + 2], az[2 * i + 2], phid[2 * i + 2], mode, R, c, imax, p, single, k4)
        for q in range(4):
            y[q] += dt / 6.0 * (k1[q] + 2 * k2[q] + 2 * k3[q] + k4[q])
        P2 = _power(y, phid[2 * i + 2], mode, R, c, imax, eta, p)
        E += 0.5 * (P1 + P2) * dt
        if abs(y[0]) > maxrel:
            maxrel = abs(y[0])
        if abs(Ke * (y[2] - phid[2 * i + 2])) < V_TH:
            n_inv += 1
        if P2 <= 0.0:
            n_off += 1
        if i % log_every == 0 and li < nlog:
            log[li, 0] = i * dt; log[li, 1] = y[0]; log[li, 2] = y[1]
            log[li, 3] = y[2]; log[li, 4] = y[3]
            log[li, 5] = P2; log[li, 6] = E
            li += 1
    return E, maxrel, log, n_inv / n, n_off / n
