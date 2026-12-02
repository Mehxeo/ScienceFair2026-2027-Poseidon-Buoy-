"""Statistics used for every comparison (paired designs: both arms see identical waves).
Why not Welch's t-test (used in 2026)? Welch assumes independent groups. Here each sea
record is run through BOTH configurations, so the correct tests are paired."""
import numpy as np
from scipy import stats


def boot_ci(d, stat=np.median, n=20000, seed=0, alpha=0.05):
    rng = np.random.default_rng(seed)
    d = np.asarray(d, float)
    bs = stat(rng.choice(d, size=(n, len(d)), replace=True), axis=1)
    return float(np.percentile(bs, 100 * alpha / 2)), float(np.percentile(bs, 100 * (1 - alpha / 2)))


def paired_compare(a, b, label=""):
    """a, b: matched arrays (same sea record). Returns effect sizes + tests for a - b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a - b
    out = dict(label=label, n=int(len(d)), mean_diff=float(d.mean()), median_diff=float(np.median(d)),
               ci95_median_diff=boot_ci(d), wins=int((d > 0).sum()), losses=int((d < 0).sum()))
    if np.allclose(d, 0):
        out.update(wilcoxon_p=1.0, paired_t_p=1.0, sign_test_p=1.0, cohen_dz=0.0)
        return out
    out["wilcoxon_p"] = float(stats.wilcoxon(d, zero_method="wilcox").pvalue)
    out["paired_t_p"] = float(stats.ttest_rel(a, b).pvalue)
    k = out["wins"]; nn = out["wins"] + out["losses"]
    out["sign_test_p"] = float(stats.binomtest(k, nn, 0.5).pvalue) if nn else 1.0
    out["cohen_dz"] = float(d.mean() / d.std(ddof=1)) if d.std(ddof=1) > 0 else float("inf")
    pos = (a > 0) & (b > 0)
    if pos.sum() >= 3:
        lr = np.log(a[pos] / b[pos])
        out["geo_mean_ratio"] = float(np.exp(lr.mean()))
        out["ci95_geo_mean_ratio"] = tuple(float(np.exp(x)) for x in boot_ci(lr, np.mean))
        out["n_ratio"] = int(pos.sum())
    return out


def holm(pvals):
    """Holm-Bonferroni adjusted p-values (controls family-wise error for several hypotheses)."""
    p = np.asarray(pvals, float); order = np.argsort(p); m = len(p)
    adj = np.empty(m); run = 0.0
    for r, i in enumerate(order):
        run = max(run, (m - r) * p[i]); adj[i] = min(1.0, run)
    return adj.tolist()


def lins_ccc(x, y):
    """Lin's concordance correlation: agreement with the 1:1 line (R^2 only measures correlation)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    sxy = np.cov(x, y, ddof=0)[0, 1]
    return float(2 * sxy / (x.var() + y.var() + (x.mean() - y.mean()) ** 2))
