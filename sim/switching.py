"""
Net-energy-aware switching interface ("only pay for the controller when it pays you back").

The break-even map shows active conversion wins in energetic seas and loses in gentle ones,
because the controller's own power (P_aux) is a fixed cost. This interface runs the passive
diode bridge by default with the microcontroller asleep (P_sleep, a few microwatts: it wakes
briefly to sample the generator voltage), and switches the active converter ON only while the
recent generator activity says it will beat passive by more than its cost.

Decision signal: exponential moving average of EMF^2 = (Ke * w_rel)^2 over time constant TAU
(the MCU can measure this from the generator voltage). Hysteresis (ON above th_on, OFF below
HYST * th_on) and a minimum dwell time stop it from chattering; every switch costs E_SW joules.
th_on is tuned on DEVELOPMENT seeds only, then frozen.

Same caveat as everything else: P_aux, P_sleep, E_SW and eta are assumptions until measured.
"""
import numpy as np
from numba import njit
from ocean_sim import _deriv, _power


@njit(cache=True)
def simulate_switching(p, ax, az, phid, dt, R, c, imax, eta, y0, single,
                       th_on, hyst, tau, min_dwell, aux_on, aux_sleep, e_sw):
    n = (ax.shape[0] - 1) // 2
    y = y0.copy()
    if single == 1:
        y[1] = y[0]; y[3] = y[2]
    Ke = p[9]
    k1 = np.zeros(4); k2 = np.zeros(4); k3 = np.zeros(4); k4 = np.zeros(4); tmp = np.zeros(4)
    E = 0.0
    mode = 0
    ema = 0.0
    a = dt / tau
    last_switch = -1e9
    n_active = 0
    n_sw = 0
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
        E += 0.5 * (P1 + P2) * dt - (aux_on if mode == 1 else aux_sleep) * dt
        if mode == 1:
            n_active += 1
        emf = Ke * (y[2] - phid[2 * i + 2])
        ema += a * (emf * emf - ema)
        t = (i + 1) * dt
        if t - last_switch >= min_dwell:
            if mode == 0 and ema > th_on:
                mode = 1; last_switch = t; n_sw += 1; E -= e_sw
            elif mode == 1 and ema < hyst * th_on:
                mode = 0; last_switch = t; n_sw += 1; E -= e_sw
    return E, n_active / n, n_sw
