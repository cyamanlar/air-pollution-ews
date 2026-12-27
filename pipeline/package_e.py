# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Package E: stronger references and fairer machine learning (December 2026).

Nothing here changes the frozen forecast (docs/08-frozen-protocol.md). Every
new method is scored beside the frozen methods on the same test year days, as
the protocol allows. The test year has been looked at before, so these scores
are exploratory. A new method can only replace a frozen one after the
prospective test on target days from 1 December 2026.

New methods (all use only data known at issue time):

    rolling MOS         linear MOS (persistence, raw CAMS) refitted at the start
                        of each month on the last 365 target days already
                        observed. It follows changes such as the CAMS upgrade
                        of 13 November 2025.
    combination         equal weight mean of the four corrections: running bias
                        correction, Kalman filter, linear MOS and the model.
    model E             the gradient boosting model with three more inputs: the
                        Kalman filter and 30 day running estimates of the recent
                        CAMS error, and the network (national or municipal).
                        Same settings, periods and stations as the frozen model.
    model E weighted    as model E, with days above the station's training 90th
                        percentile given weight 3 in the absolute error loss.
    model E cleaned     as model E, trained and run on hourly data after removing
                        stuck values (6 or more identical non-zero hours), runs
                        of 3 or more zero hours (PM and NO2) and hours with
                        PM2.5 above PM10. Scored against the original data.

Intervals: online quantile tracking (an adaptive conformal method) of the
model's 80 % interval and of a new 80 % interval around the Kalman filter,
updated with each observed day.

Alerts: sensitivity of the level 2 alert to the NO2 threshold (50 to 80).

Inputs: the same as train_model.py, plus data/processed/model/predictions.csv
and skill_check.csv from train_model.py.
Outputs: data/processed/model_e/*.csv and docs/11-package-e.md

Example:
    python pipeline/package_e.py
"""
import numpy as np
import pandas as pd

import alert_rules as ar
import train_model as tm
import verification
from reference_forecasts import add_references, kalman_bias, running_bias

OUT = tm.PROCESSED / "model_e"
DOC = tm.ROOT / "docs" / "11-package-e.md"
KEYS = ["station", "pollutant", "lead_day", "issue_day"]
ROLL_DAYS = 365
HIGH_WEIGHT = 3.0
STUCK_HOURS = 6
ZERO_HOURS = 3
TARGET = 0.8
ETA = 0.05  # step of the quantile tracking, as a share of the interval width
NO2_LEVEL2 = [50, 60, 70, 80]
NEW = ["rolling MOS", "combination", "model E", "model E weighted", "model E cleaned"]
E_FEATURES = tm.FEATURES + ["kalman_bias", "running_bias", "is_sim"]


# ---------------------------------------------------------------- data

def clean_hourly(obs: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Remove stuck values, zero runs and PM2.5 above PM10. Returns the cleaned
    hours and a count of removed hours per station and pollutant."""
    obs = obs.sort_values(["station", "pollutant", "time_utc"]).copy()
    obs["drop_stuck"] = False
    obs["drop_zero"] = False
    for _, g in obs.groupby(["station", "pollutant"]):
        v = g["value"].to_numpy(dtype=float)
        tdiff = g["time_utc"].diff().dt.total_seconds().fillna(3600).to_numpy()
        new_run = np.r_[True, (v[1:] != v[:-1]) | (tdiff[1:] != 3600)]
        run_id = np.cumsum(new_run)
        run_len = pd.Series(run_id).map(pd.Series(run_id).value_counts()).to_numpy()
        stuck = (run_len >= STUCK_HOURS) & (v > 0)
        zero = (run_len >= ZERO_HOURS) & (v == 0) & (g["pollutant"].iloc[0] != "o3")
        obs.loc[g.index, "drop_stuck"] = stuck
        obs.loc[g.index, "drop_zero"] = zero
    wide = obs.pivot_table(index=["station", "time_utc"], columns="pollutant", values="value", aggfunc="first")
    bad = wide.index[(wide.get("pm25") > wide.get("pm10")).fillna(False)] if "pm25" in wide else []
    bad = pd.MultiIndex.from_tuples(list(bad), names=["station", "time_utc"]) if len(bad) else None
    obs["drop_pm"] = False
    if bad is not None:
        idx = pd.MultiIndex.from_frame(obs[["station", "time_utc"]])
        obs["drop_pm"] = idx.isin(bad) & (obs["pollutant"] == "pm25").to_numpy()
    obs["drop"] = obs["drop_stuck"] | obs["drop_zero"] | obs["drop_pm"]
    counts = obs.groupby(["station", "pollutant"]).agg(
        hours=("value", "size"), stuck=("drop_stuck", "sum"), zero=("drop_zero", "sum"),
        pm25_above_pm10=("drop_pm", "sum"), removed=("drop", "sum")).reset_index()
    counts["removed_share"] = counts["removed"] / counts["hours"]
    return obs.loc[~obs["drop"], ["time_utc", "pollutant", "value", "station"]], counts


def table(obs: pd.DataFrame, cams: pd.DataFrame) -> pd.DataFrame:
    obs_day, pers = tm.observed(obs)
    t = tm.build_table(obs_day, pers, cams)
    t["raw CAMS"] = t["raw_cams"]
    t["kalman_bias"] = np.nan
    t["running_bias"] = np.nan
    t = t.sort_values(KEYS)
    for _, g in t.groupby(["station", "pollutant", "lead_day"]):
        t.loc[g.index, "kalman_bias"] = g["raw CAMS"] - kalman_bias(g)
        t.loc[g.index, "running_bias"] = g["raw CAMS"] - running_bias(g)
    src = {s["station"]: s["source"] for s in tm.STATIONS}
    t["is_sim"] = (t["station"].map(src) == "sim").astype(int)
    return t


# ---------------------------------------------------------------- methods

def rolling_mos(t: pd.DataFrame, period=tm.TEST) -> pd.DataFrame:
    """Linear MOS refitted at the start of each month on the last ROLL_DAYS observed target days."""
    cols = ["persistence", "raw CAMS"]
    out = []
    months = pd.date_range(period[0], period[1], freq="MS")
    for (st, pol, lead), g in t.groupby(["station", "pollutant", "lead_day"]):
        ok = g[cols].notna().all(axis=1)
        for m in months:
            fit = g[ok & g["obs"].notna() & (g["target_day"] < m) & (g["target_day"] >= m - pd.Timedelta(days=ROLL_DAYS))]
            use = g[ok & (g["issue_day"] >= m) & (g["issue_day"] < m + pd.offsets.MonthBegin(1))]
            if len(fit) < 60 or use.empty:
                continue
            a = np.column_stack([np.ones(len(fit)), fit[cols].to_numpy(dtype=float)])
            coef, *_ = np.linalg.lstsq(a, fit["obs"].to_numpy(dtype=float), rcond=None)
            x = np.column_stack([np.ones(len(use)), use[cols].to_numpy(dtype=float)])
            out.append(use[KEYS].assign(**{"rolling MOS": np.clip(x @ coef, 0, None)}))
    return pd.concat(out, ignore_index=True)


def fit_weighted(X, y, w):
    from sklearn.ensemble import HistGradientBoostingRegressor

    m = HistGradientBoostingRegressor(loss="absolute_error", learning_rate=0.05, max_iter=300,
                                      max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0,
                                      early_stopping=False, random_state=tm.SEED)
    return m.fit(X, y, sample_weight=w)


def model_e(t: pd.DataFrame, name: str, high: pd.Series | None = None) -> pd.DataFrame:
    """Median gradient boosting with the extra inputs, trained on all 12 stations."""
    out = []
    usable = t["persistence"].notna() & t["cams_own"].notna()
    for (pol, lead), g in t[usable].groupby(["pollutant", "lead_day"]):
        tr = g[tm.between(g, tm.TRAIN) & g["obs"].notna()]
        te = g[tm.between(g, tm.TEST)]
        w = np.ones(len(tr))
        if high is not None:
            thr = high.reindex(pd.MultiIndex.from_arrays([tr["station"], tr["pollutant"]])).to_numpy()
            w = np.where(tr["obs"].to_numpy() > thr, HIGH_WEIGHT, 1.0)
        m = fit_weighted(tr[E_FEATURES], tr["obs"] - tr["persistence"], w)
        out.append(te[KEYS].assign(**{name: np.clip(te["persistence"].to_numpy() + m.predict(te[E_FEATURES]), 0, None)}))
    return pd.concat(out, ignore_index=True)


# ---------------------------------------------------------------- intervals

def quantile_tracking(g: pd.DataFrame, lo: np.ndarray, hi: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Widen or narrow an interval online. At each issue day the offset q is
    updated with every target day observed since the last issue day:
    q += eta * (miss - (1 - TARGET)), with eta a share of that day's width."""
    g = g.reset_index(drop=True)
    order = np.argsort(g["issue_day"].to_numpy())
    obs = g["obs"].to_numpy(dtype=float)
    width = np.maximum(hi - lo, 1e-6)
    q = 0.0
    lo_a, hi_a = np.full(len(g), np.nan), np.full(len(g), np.nan)
    pending = []  # (target_day, index)
    done = set()
    for i in order:
        issue = g.at[i, "issue_day"]
        for td, j in sorted(pending):
            if td <= issue - pd.Timedelta(days=1) and j not in done:
                done.add(j)
                if np.isfinite(obs[j]):
                    miss = float(obs[j] < lo_a[j] or obs[j] > hi_a[j])
                    q = q + ETA * width[j] * (miss - (1 - TARGET))
        pending = [(td, j) for td, j in pending if j not in done]
        lo_a[i] = max(lo[i] - q, 0.0)
        hi_a[i] = hi[i] + q
        pending.append((g.at[i, "target_day"], i))
    return lo_a, hi_a


def interval_scores(p: pd.DataFrame, name: str, lo: str, hi: str) -> list:
    a = 1 - TARGET
    rows = []
    p = p.dropna(subset=["obs", lo, hi])
    p = p.assign(season=p["target_day"].dt.month.map(tm.SEASONS))
    for (pol, season), g in pd.concat([p.assign(season="all year"), p]).groupby(["pollutant", "season"]):
        y, l, u = g["obs"], g[lo], g[hi]
        score = (u - l) + 2 / a * (l - y).clip(lower=0) + 2 / a * (y - u).clip(lower=0)
        rows.append({"interval": name, "pollutant": pol, "season": season, "days": len(g),
                     "coverage": ((y >= l) & (y <= u)).mean(), "mean_width": (u - l).mean(),
                     "interval_score": score.mean()})
    return rows


def intervals(pred: pd.DataFrame, ref_all: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Static and tracked intervals for the model, and a tracked interval for the Kalman filter."""
    out, rows = [], []
    for (st, pol, lead), g in pred.groupby(["station", "pollutant", "lead_day"]):
        g = g.sort_values("issue_day").reset_index(drop=True)
        lo_m, hi_m = quantile_tracking(g, g["lower80"].to_numpy(), g["upper80"].to_numpy())
        # Kalman interval: start from the 10 % and 90 % Kalman errors of Jan to Nov 2025 (before the test year)
        h = ref_all[(ref_all["station"] == st) & (ref_all["pollutant"] == pol) & (ref_all["lead_day"] == lead)
                    & tm.between(ref_all, tm.SELECT_VALID)]
        e = (h["obs"] - h["CAMS Kalman filter"]).dropna()
        e10, e90 = (e.quantile(0.1), e.quantile(0.9)) if len(e) > 30 else (0.0, 0.0)
        k = g["CAMS Kalman filter"].to_numpy()
        lo_k, hi_k = quantile_tracking(g, np.maximum(k + e10, 0), k + e90)
        out.append(g[KEYS + ["target_day", "obs"]].assign(model_lower_tracked=lo_m, model_upper_tracked=hi_m,
                                                           kalman_lower=np.maximum(k + e10, 0), kalman_upper=k + e90,
                                                           kalman_lower_tracked=lo_k, kalman_upper_tracked=hi_k,
                                                           lower80=g["lower80"], upper80=g["upper80"]))
    iv = pd.concat(out, ignore_index=True)
    rows += interval_scores(iv, "model, conformal (frozen)", "lower80", "upper80")
    rows += interval_scores(iv, "model, tracked", "model_lower_tracked", "model_upper_tracked")
    rows += interval_scores(iv, "Kalman filter, 2025 errors", "kalman_lower", "kalman_upper")
    rows += interval_scores(iv, "Kalman filter, tracked", "kalman_lower_tracked", "kalman_upper_tracked")
    return iv, pd.DataFrame(rows)


# ---------------------------------------------------------------- alerts

def no2_sensitivity(pred_all: pd.DataFrame, skill: pd.DataFrame) -> pd.DataFrame:
    rows = []
    default = ar.LEVELS["no2"]
    try:
        for thr in NO2_LEVEL2:
            ar.LEVELS["no2"] = (default[0], thr, default[2])
            for fixed, label in ((None, "selected method"), ("CAMS Kalman filter", "CAMS Kalman filter everywhere")):
                d = ar.district_levels(ar.chosen_forecast(pred_all, skill, fixed))
                for r in ar.verify(d, label):
                    if r["event"] == "level 2 or higher" and r["rule"] == "median forecast" and r["lead_day"] == 1:
                        rows.append({"no2_level2_threshold": thr, **r})
    finally:
        ar.LEVELS["no2"] = default
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- main

def main() -> None:
    obs = tm.load_obs()
    cams = tm.cams_daily()
    t = table(obs, cams)
    obs_c, removed = clean_hourly(obs)
    t_c = table(obs_c, cams)

    train_obs = t[tm.between(t, tm.TRAIN) & (t["lead_day"] == 1)].drop_duplicates(["station", "pollutant", "target_day"])
    high = train_obs.groupby(["station", "pollutant"])["obs"].quantile(0.9)

    ref_all = add_references(t, tm.between(t, tm.TRAIN))
    new = [rolling_mos(t), model_e(t, "model E"), model_e(t, "model E weighted", high), model_e(t_c, "model E cleaned")]

    pred_all = pd.read_csv(tm.OUT / "predictions.csv", parse_dates=["issue_day", "target_day"])
    skill = pd.read_csv(tm.OUT / "skill_check.csv")
    pred = pred_all[pred_all["run"] == "pooled"].copy()
    for n in new:
        pred = pred.merge(n, on=KEYS, how="left")
    pred["combination"] = pred[["CAMS bias corrected", "CAMS Kalman filter", "linear MOS", "model"]].mean(axis=1)
    frozen = tm.ALL_METHODS + ["operational"]
    methods = frozen + NEW
    days_before = len(pred.dropna(subset=["obs"] + frozen))
    pred = pred.dropna(subset=["obs"] + methods)

    summary = verification.skill_summary(pred, methods)
    pairs = [(m, "CAMS Kalman filter") for m in NEW] + [(m, "operational") for m in NEW] + [
        ("model E", "model"), ("model E weighted", "model E"), ("model E cleaned", "model E"),
        ("rolling MOS", "linear MOS"), ("combination", "model E")]
    agg = verification.aggregate_test(pred, methods, pairs)
    hv = verification.high_values(pred, methods, high)
    best = []
    for (st, pol, lead), g in pred.groupby(["station", "pollutant", "lead_day"]):
        mae = {m: (g[m] - g["obs"]).abs().mean() for m in methods}
        refs = {m: mae[m] for m in tm.REFERENCES + ["rolling MOS"]}
        best.append({"station": st, "pollutant": pol, "lead_day": lead, "days": len(g), **mae,
                     "best_reference": min(refs, key=refs.get),
                     "best_of_all": min(mae, key=mae.get)})
    best = pd.DataFrame(best)
    iv, ivs = intervals(pred, ref_all)
    sens = no2_sensitivity(pred_all, skill)

    OUT.mkdir(parents=True, exist_ok=True)
    pred.round(3).to_csv(OUT / "predictions_e.csv", index=False)
    summary.round(3).to_csv(OUT / "skill_summary_e.csv", index=False)
    agg.round(3).to_csv(OUT / "aggregate_test_e.csv", index=False)
    hv.round(3).to_csv(OUT / "high_values_e.csv", index=False)
    best.round(3).to_csv(OUT / "series_mae_e.csv", index=False)
    iv.round(3).to_csv(OUT / "intervals_e.csv", index=False)
    ivs.round(3).to_csv(OUT / "interval_scores_e.csv", index=False)
    removed.round(4).to_csv(OUT / "cleaning_removed.csv", index=False)
    sens.round(3).to_csv(OUT / "no2_threshold_sensitivity.csv", index=False)
    pd.Series({"days_frozen_methods": days_before, "days_all_methods": len(pred)}).to_csv(OUT / "days.csv")
    write_doc()
    pd.set_option("display.width", 250)
    print("days", days_before, len(pred))
    print(agg.round(2).to_string(index=False))


def _table(df: pd.DataFrame) -> str:
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].astype(str).str.replace("|", "\\|", regex=False)
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False))


def write_doc() -> None:
    s = pd.read_csv(OUT / "skill_summary_e.csv")
    a = pd.read_csv(OUT / "aggregate_test_e.csv")
    h = pd.read_csv(OUT / "high_values_e.csv")
    b = pd.read_csv(OUT / "series_mae_e.csv")
    iv = pd.read_csv(OUT / "interval_scores_e.csv")
    rm = pd.read_csv(OUT / "cleaning_removed.csv")
    se = pd.read_csv(OUT / "no2_threshold_sensitivity.csv")
    d = pd.read_csv(OUT / "days.csv", index_col=0).iloc[:, 0]

    parts = ["# Package E: stronger references and fairer machine learning",
             "",
             "Generated by `pipeline/package_e.py`. Do not edit by hand. Nothing here changes the frozen forecast "
             "(`docs/08-frozen-protocol.md`). The new methods are scored beside the frozen ones on the same test year days. "
             "The test year has been looked at before, so these scores are exploratory. A new method can replace a frozen one "
             "only after the prospective test on target days from 1 December 2026.",
             "",
             f"Days scored: {int(d['days_all_methods'])} station, pollutant, lead and day rows where all methods exist "
             f"({int(d['days_frozen_methods'])} for the frozen methods alone). The cleaned model loses the days whose cleaned "
             "persistence is missing, so the frozen numbers here differ slightly from `docs/tables.md`.",
             "",
             "Not done: ensemble model output statistics on the CAMS ensemble members needs the member fields, which are not in "
             "the downloaded archive (only the ensemble median). Weather forecast inputs need a forecast product.",
             "",
             "## 1. Skill over all series and by pollutant",
             "",
             "Mean skill over all 24 series (%).",
             "",
             _table(s[s["pollutant"] == "all"].drop(columns=["lead_day"]).round(1)),
             "",
             "Mean skill against the Kalman filter by pollutant and lead (%).",
             "",
             _table(s[(s["pollutant"] != "all") & (s["reference"] == "CAMS Kalman filter")
                      & s["method"].isin(["model", "operational"] + NEW)].drop(columns=["reference"]).round(1)),
             "",
             "## 2. Paired 7 day block bootstrap",
             "",
             "Points of skill against persistence. Positive means the first method is better.",
             "",
             _table(a.round(1)),
             "",
             "## 3. Per series MAE (µg/m³)",
             "",
             _table(b.round(2)),
             "",
             "## 4. High values above the training 90th percentile",
             "",
             _table(h.round(2)),
             "",
             "## 5. Intervals (target coverage 80 %)",
             "",
             "Interval score: width plus 10 times the distance by which the observation falls outside (lower is better).",
             "",
             _table(iv.round(2)),
             "",
             "## 6. Data cleaning, removed hours",
             "",
             _table(rm[rm["removed"] > 0].round(3)),
             "",
             "## 7. Level 2 alert and the NO2 threshold, lead +1 d, median forecast",
             "",
             _table(se[["no2_level2_threshold", "forecast", "district", "event_days", "hits", "misses", "false_alarms",
                        "pod", "far", "sedi"]].round(2)),
             ""]
    DOC.write_text("\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    main()
