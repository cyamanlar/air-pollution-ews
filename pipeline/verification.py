# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Verification scores that do not reward ordinary days only.

Added after the second independent review (December 2026).

    skill_summary      MAE skill score of each method against persistence and
                       against the Kalman filter, averaged per pollutant and
                       lead. A skill score is scale free, so pollutants with
                       large concentrations do not dominate the average.
    aggregate_test     paired moving block bootstrap of the mean skill score
                       over all pilot series. Blocks of 7 target days are drawn
                       jointly for all series, which keeps the correlation
                       between series and between days.
    high_values        scores for high values that condition on nothing.
                       Choosing days because the observation was high favours
                       forecasts that overpredict (the forecaster's dilemma,
                       Lerch et al. 2017). Instead:
                         twAE   threshold weighted absolute error
                                |max(f, t) - max(o, t)|, the threshold
                                weighted CRPS of a point forecast. Only values
                                above t count, whatever the forecast or the
                                observation was.
                         POD, FAR, CSI and SEDI for f > t against o > t, with
                                95 % Wilson intervals for POD and FAR. SEDI is
                                the symmetric extremal dependence index of
                                Ferro and Stephenson (2011), suited to rare
                                events.
                       t is the 90th percentile of the station's observed
                       values in the training period.
"""
import numpy as np
import pandas as pd

BLOCK = 7
REPS = 2000
SEED = 0


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return np.nan, np.nan
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return float(c - h), float(c + h)


def sedi(hits: int, misses: int, fas: int, cns: int) -> float:
    """Symmetric extremal dependence index. NaN when a rate is 0 or 1."""
    if hits + misses == 0 or fas + cns == 0:
        return np.nan
    h = hits / (hits + misses)
    f = fas / (fas + cns)
    if h in (0.0, 1.0) or f in (0.0, 1.0):
        return np.nan
    num = np.log(f) - np.log(h) - np.log(1 - f) + np.log(1 - h)
    den = np.log(f) + np.log(h) + np.log(1 - f) + np.log(1 - h)
    return float(num / den)


def contingency(fc: pd.Series, obs: pd.Series, thr: float) -> dict:
    fo, ob = fc > thr, obs > thr
    h, m = int((fo & ob).sum()), int((~fo & ob).sum())
    fa, cn = int((fo & ~ob).sum()), int((~fo & ~ob).sum())
    pod_lo, pod_hi = wilson(h, h + m)
    far_lo, far_hi = wilson(fa, h + fa)
    return {"events": h + m, "hits": h, "misses": m, "false_alarms": fa,
            "pod": h / (h + m) if h + m else np.nan, "pod_low": pod_lo, "pod_high": pod_hi,
            "far": fa / (h + fa) if h + fa else np.nan, "far_low": far_lo, "far_high": far_hi,
            "csi": h / (h + m + fa) if h + m + fa else np.nan, "sedi": sedi(h, m, fa, cn)}


def high_values(pred: pd.DataFrame, methods: list[str], high: pd.Series) -> pd.DataFrame:
    """twAE and event scores above the training period 90th percentile."""
    rows = []
    for (st, pol, lead), g in pred.groupby(["station", "pollutant", "lead_day"]):
        g = g.dropna(subset=["obs"] + methods)
        t = high.get((st, pol), np.nan)
        if len(g) < 30 or not np.isfinite(t):
            continue
        for m in methods:
            twae = (np.maximum(g[m], t) - np.maximum(g["obs"], t)).abs().mean()
            rows.append({"station": st, "pollutant": pol, "lead_day": lead, "method": m, "days": len(g),
                         "threshold_p90": t, "twae": twae, **contingency(g[m], g["obs"], t)})
        if {"upper80"} <= set(g.columns):
            # pinball loss of the model's 90 % quantile (upper end of the 80 % interval)
            u = g["upper80"]
            pin = np.where(g["obs"] >= u, 0.9 * (g["obs"] - u), 0.1 * (u - g["obs"])).mean()
            rows.append({"station": st, "pollutant": pol, "lead_day": lead, "method": "model q90 (pinball)",
                         "days": len(g), "threshold_p90": t, "twae": np.nan, "pinball_q90": pin})
    return pd.DataFrame(rows)


def series_mae(pred: pd.DataFrame, methods: list[str]) -> pd.DataFrame:
    rows = []
    for (st, pol, lead), g in pred.groupby(["station", "pollutant", "lead_day"]):
        g = g.dropna(subset=["obs"] + methods)
        if len(g) < 30:
            continue
        rows.append({"station": st, "pollutant": pol, "lead_day": lead, "days": len(g),
                     **{m: (g[m] - g["obs"]).abs().mean() for m in methods}})
    return pd.DataFrame(rows)


def skill_summary(pred: pd.DataFrame, methods: list[str]) -> pd.DataFrame:
    """Mean MAE skill score per pollutant and lead, against persistence and the Kalman filter."""
    s = series_mae(pred, methods)
    out = []
    for ref in ("persistence", "CAMS Kalman filter"):
        for m in methods:
            ss = 1 - s[m] / s[ref]
            tab = s.assign(ss=ss).groupby(["pollutant", "lead_day"])["ss"].agg(["mean", "count"])
            for (pol, lead), r in tab.iterrows():
                out.append({"reference": ref, "method": m, "pollutant": pol, "lead_day": lead,
                            "series": int(r["count"]), "skill_pct": 100 * r["mean"],
                            "series_better": int((ss[(s.pollutant == pol) & (s.lead_day == lead)] > 0).sum())})
            out.append({"reference": ref, "method": m, "pollutant": "all", "lead_day": 0,
                        "series": len(s), "skill_pct": 100 * ss.mean(), "series_better": int((ss > 0).sum())})
    return pd.DataFrame(out)


def aggregate_test(pred: pd.DataFrame, methods: list[str], pairs: list[tuple[str, str]]) -> pd.DataFrame:
    """Overall test, and the same test for each pollutant on its own."""
    parts = [_aggregate(pred, methods, pairs).assign(pollutant="all")]
    for pol, g in pred.groupby("pollutant"):
        parts.append(_aggregate(g, methods, pairs).assign(pollutant=pol))
    return pd.concat(parts, ignore_index=True)


def _aggregate(pred: pd.DataFrame, methods: list[str], pairs: list[tuple[str, str]]) -> pd.DataFrame:
    """Paired block bootstrap of the mean skill score (against persistence) over all series.

    For each pair (a, b) the statistic is the mean over series of
    MAE(b) / MAE(persistence) - MAE(a) / MAE(persistence), i.e. how many
    percentage points of skill a gains over b. Positive means a is better.
    """
    p = pred.dropna(subset=["obs"] + methods).copy()
    p["key"] = list(zip(p["station"], p["pollutant"], p["lead_day"]))
    keys = sorted(p["key"].unique())
    days = pd.date_range(p["target_day"].min(), p["target_day"].max(), freq="D")
    err = {m: p.pivot_table(index="target_day", columns="key", values=m, aggfunc="first")
           .reindex(index=days, columns=keys).sub(
               p.pivot_table(index="target_day", columns="key", values="obs", aggfunc="first")
               .reindex(index=days, columns=keys)).abs().to_numpy()
           for m in methods}
    n = len(days)
    rng = np.random.default_rng(SEED)
    starts = rng.integers(0, n - BLOCK + 1, size=(REPS, int(np.ceil(n / BLOCK))))
    idx = (starts[:, :, None] + np.arange(BLOCK)).reshape(REPS, -1)[:, :n]

    def stat(a: str, b: str, rows) -> float:
        pers = np.nanmean(err["persistence"][rows], axis=0)
        return float(np.nanmean((np.nanmean(err[b][rows], axis=0) - np.nanmean(err[a][rows], axis=0)) / pers))

    out = []
    allrows = np.arange(n)
    for a, b in pairs:
        point = stat(a, b, allrows)
        boot = np.array([stat(a, b, idx[r]) for r in range(REPS)])
        lo, hi = np.quantile(boot, [0.025, 0.975])
        out.append({"method": a, "against": b, "series": len(keys), "skill_gain_pct": 100 * point,
                    "ci_low_pct": 100 * lo, "ci_high_pct": 100 * hi, "clear": bool(lo > 0 or hi < 0)})
    return pd.DataFrame(out)
