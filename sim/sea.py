"""
Ocean mode, part 2: full-scale irregular seas and the resulting motion of the pendulum hinge.

Wave spectra:
  - JONSWAP (Hasselmann et al. 1973), standard DNV-RP-C205 form, set by Hs, Tp, gamma.
  - Two-peak seas (wind sea + swell) as the sum of two JONSWAP spectra.
  - Measured NOAA NDBC spectral density files (swden format) via load_ndbc_swden().
Time series: random-phase superposition of N components (seeded, reproducible).
Hinge motion: buoy surge/heave/pitch from RAOs; hinge at height h above G, so
   X_p = x + h sin(phi),  Z_p = z + h cos(phi)  (exact rigid-body kinematics).
"""
import numpy as np
from hydro import G, raos


def jonswap(w, Hs, Tp, gamma=3.3):
    wp = 2 * np.pi / Tp
    sig = np.where(w <= wp, 0.07, 0.09)
    Ag = 1 - 0.287 * np.log(gamma)
    r = np.exp(-((w - wp) ** 2) / (2 * sig ** 2 * wp ** 2))
    return Ag * 5 / 16 * Hs ** 2 * wp ** 4 * w ** -5 * np.exp(-1.25 * (wp / w) ** 4) * gamma ** r


def two_peak(w, Hs1, Tp1, Hs2, Tp2, gamma1=3.3, gamma2=5.0):
    return jonswap(w, Hs1, Tp1, gamma1) + jonswap(w, Hs2, Tp2, gamma2)


def load_ndbc_swden(path):
    """Parse an NDBC historical spectral density file (.txt, 'swden').
    Returns list of (timestamp string, f [Hz] array, S(f) [m^2/Hz] array)."""
    rows = [ln.split() for ln in open(path) if ln.strip()]
    head = rows[0]
    nt = 5 if (len(head) > 5 and head[4].lstrip("#").lower() == "mm") else 4
    freqs = np.array([float(x) for x in head[nt:]])
    out = []
    for r in rows[1:]:
        if r[0].startswith("#"):
            continue
        vals = np.array([float(x) for x in r[nt:]])
        vals[vals >= 999] = 0.0
        out.append(("-".join(r[:nt]), freqs, vals))
    return out


def spectrum_from_ndbc(f, Sf):
    """Convert S(f) [m^2/Hz] to a function S(w) [m^2 s/rad]."""
    w = 2 * np.pi * f
    return lambda ww: np.interp(ww, w, Sf / (2 * np.pi), left=0, right=0)


def components(S, seed, n=150, wmin=0.25, wmax=4.0):
    """Random-phase components. S: callable S(w). Returns w, amplitude a, phase."""
    rng = np.random.default_rng(seed)
    edges = np.linspace(wmin, wmax, n + 1)
    dw = edges[1] - edges[0]
    w = edges[:-1] + rng.uniform(0, 1, n) * dw        # jittered: no repeat period
    a = np.sqrt(2 * S(w) * dw)
    ph = rng.uniform(0, 2 * np.pi, n)
    return w, a, ph


def hinge_motion(bp, w, a, ph, T, dt, chunk=200000):
    """Hinge acceleration (ax, az) and buoy pitch rate, sampled every dt/2 for RK4.
    Also returns buoy motion at 20 Hz for plots / visualizer."""
    X = raos(bp, w)                                   # (n, 3): surge, heave, pitch per metre
    h = bp["pivot_z"] - bp["zg"]
    t = np.arange(0, 2 * int(round(T / dt)) + 1) * (dt / 2)
    amp = a[:, None] * X                              # complex amplitudes per component & dof
    ax = np.empty_like(t); az = np.empty_like(t); pd = np.empty_like(t)
    for s in range(0, len(t), chunk):
        tt = t[s:s + chunk]
        E = np.exp(-1j * (np.outer(tt, w)) + 1j * ph)  # (nt, n)
        q = (E @ amp).real                            # surge, heave, pitch
        qd = (E @ (amp * (-1j * w)[:, None])).real
        qdd = (E @ (amp * (-(w ** 2))[:, None])).real
        phi, dphi, ddphi = q[:, 2], qd[:, 2], qdd[:, 2]
        ax[s:s + len(tt)] = qdd[:, 0] + h * (ddphi * np.cos(phi) - dphi ** 2 * np.sin(phi))
        az[s:s + len(tt)] = qdd[:, 1] - h * (ddphi * np.sin(phi) + dphi ** 2 * np.cos(phi))
        pd[s:s + len(tt)] = dphi
    # coarse record for the visualizer
    tv = np.arange(0, T, 1 / 20.0)
    Ev = np.exp(-1j * np.outer(tv, w) + 1j * ph)
    qv = (Ev @ amp).real
    return dict(t=t, ax=ax, az=az, phidot=pd, h=h,
                vis_t=tv, surge=qv[:, 0], heave=qv[:, 1], pitch=qv[:, 2])


def elevation(x, t, w, a, ph):
    """Deep-water surface elevation eta(x, t) for waves travelling +x."""
    k = w ** 2 / G
    x = np.atleast_1d(x)
    return (a[None, :] * np.cos(np.outer(x, k) - w[None, :] * t + ph[None, :])).sum(1)
