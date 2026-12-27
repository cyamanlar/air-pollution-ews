# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Standard corrections of the raw CAMS forecast, used as reference forecasts.

These are the simple post-processing methods that air quality forecasting
already uses. A machine learning model should beat them before it is said to
add value. All three use only data known at the issue time (10 UTC).

    CAMS bias corrected   raw CAMS minus its mean error over the last 30
                          target days already observed (at least 10 days)
    CAMS Kalman filter    raw CAMS minus a bias estimate from a scalar Kalman
                          filter, updated with each observed target day
    linear MOS            linear regression of the observed value on
                          persistence and raw CAMS, fitted per station,
                          pollutant and lead day on a training period

A target day d - 1 is observed by the issue time of day d (its last hour ends
at 21 UTC on day d - 1), so the bias estimate for issue day d uses target days
up to d - 1.

The Kalman filter treats the CAMS bias as a random walk. The ratio of the
random walk variance to the observation error variance is fixed at 0.06 and
was not tuned. The filter starts with a bias of zero.
"""
import numpy as np
import pandas as pd

BIAS_WINDOW_DAYS = 30
BIAS_MIN_DAYS = 10
KALMAN_RATIO = 0.06

METHODS = ["persistence", "raw CAMS", "CAMS bias corrected", "CAMS Kalman filter", "linear MOS"]


def _error_by_target_day(g: pd.DataFrame) -> pd.Series:
    """Daily CAMS error (forecast minus observed), indexed by target day."""
    e = (g["raw CAMS"] - g["obs"]).groupby(g["target_day"]).mean().dropna()
    full = pd.date_range(g["target_day"].min(), g["target_day"].max(), freq="D")
    return e.reindex(full)


def running_bias(g: pd.DataFrame) -> pd.Series:
    """Bias corrected CAMS for one station, pollutant and lead day."""
    e = _error_by_target_day(g)
    bias = e.rolling(BIAS_WINDOW_DAYS, min_periods=BIAS_MIN_DAYS).mean()  # window ends at day t
    at_issue = bias.reindex(g["issue_day"] - pd.Timedelta(days=1)).to_numpy()
    return pd.Series(g["raw CAMS"].to_numpy() - at_issue, index=g.index)


def kalman_bias(g: pd.DataFrame) -> pd.Series:
    """Kalman filter corrected CAMS for one station, pollutant and lead day."""
    e = _error_by_target_day(g)
    x, p = 0.0, 1.0
    state = {}
    for day, err in e.items():
        p = p + KALMAN_RATIO
        if np.isfinite(err):
            k = p / (p + 1.0)
            x = x + k * (err - x)
            p = (1.0 - k) * p
        state[day] = x
    s = pd.Series(state)
    at_issue = s.reindex(g["issue_day"] - pd.Timedelta(days=1)).to_numpy()
    return pd.Series(g["raw CAMS"].to_numpy() - at_issue, index=g.index)


def linear_mos(g: pd.DataFrame, train: pd.Series) -> pd.Series:
    """Linear MOS for one station, pollutant and lead day, fitted on the rows in train."""
    cols = ["persistence", "raw CAMS"]
    fit = g[train & g[cols].notna().all(axis=1) & g["obs"].notna()]
    out = pd.Series(np.nan, index=g.index)
    if len(fit) < 60:
        return out
    a = np.column_stack([np.ones(len(fit)), fit[cols].to_numpy(dtype=float)])
    coef, *_ = np.linalg.lstsq(a, fit["obs"].to_numpy(dtype=float), rcond=None)
    ok = g[cols].notna().all(axis=1)
    x = np.column_stack([np.ones(int(ok.sum())), g.loc[ok, cols].to_numpy(dtype=float)])
    out.loc[ok] = np.clip(x @ coef, 0, None)
    return out


def add_references(t: pd.DataFrame, train: pd.Series) -> pd.DataFrame:
    """Add the three corrected CAMS forecasts to a table with one row per
    station, pollutant, lead day and issue day. Needs the columns station,
    pollutant, lead_day, issue_day, target_day, obs, persistence and raw CAMS.
    train marks the rows used to fit the linear MOS."""
    t = t.sort_values(["station", "pollutant", "lead_day", "issue_day"]).copy()
    train = train.reindex(t.index)
    for col in ("CAMS bias corrected", "CAMS Kalman filter", "linear MOS"):
        t[col] = np.nan
    for _, g in t.groupby(["station", "pollutant", "lead_day"]):
        t.loc[g.index, "CAMS bias corrected"] = running_bias(g)
        t.loc[g.index, "CAMS Kalman filter"] = kalman_bias(g)
        t.loc[g.index, "linear MOS"] = linear_mos(g, train.loc[g.index])
    for col in ("CAMS bias corrected", "CAMS Kalman filter"):
        t[col] = t[col].clip(lower=0)
    return t
