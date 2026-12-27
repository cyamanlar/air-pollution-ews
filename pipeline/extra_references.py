# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Extra checks added after the third independent review (December 2026).

Nothing here changes the frozen forecast (docs/08-frozen-protocol.md). The new
reference forecasts are scored beside the frozen methods, as the protocol
allows.

    log Kalman filter   Kalman filter bias correction on the log scale, so the
                        correction is a ratio, not an offset. Same variance
                        ratio (0.06) as the additive filter, not tuned.
    climatology         mean observed value for the same station, pollutant
                        and day of year (31 day window) in the training period.
    standard metrics    bias, RMSE, correlation and MAE per method and
                        pollutant on the test year.
    CAMS upgrades       the CAMS European system changed on 13 November 2024
                        (U9) and 13 November 2025 (U10). Static methods fitted
                        on 2024 (the selection fit of the model and the linear
                        MOS) are scored by month from January 2025 to November
                        2026 against the adaptive Kalman filter, so a step at
                        an upgrade would show as a jump in the monthly gap.
                        Season and upgrade fall on the same date both years,
                        so the check can show a change but cannot prove its
                        cause.

Inputs: the same as train_model.py.
Outputs: data/processed/model_extra/*.csv and docs/09-third-review-checks.md

Example:
    python pipeline/extra_references.py
"""
import numpy as np
import pandas as pd

import train_model as tm
import verification
from reference_forecasts import KALMAN_RATIO, add_references

OUT = tm.PROCESSED / "model_extra"
UPGRADES = {"U9": "2024-11-13", "U10": "2025-11-13"}
STATIC_PERIOD = ("2025-01-01", "2026-11-30")
FLOOR = 1.0  # µg/m³, keeps logs finite


def log_kalman(g: pd.DataFrame) -> pd.Series:
    """Ratio (log scale) Kalman filter correction for one station, pollutant and lead day."""
    lc = np.log(g["raw CAMS"].clip(lower=FLOOR))
    lo = np.log(g["obs"].clip(lower=FLOOR))
    e = (lc - lo).groupby(g["target_day"]).mean().dropna()
    e = e.reindex(pd.date_range(g["target_day"].min(), g["target_day"].max(), freq="D"))
    x, p, state = 0.0, 1.0, {}
    for day, err in e.items():
        p += KALMAN_RATIO
        if np.isfinite(err):
            k = p / (p + 1.0)
            x += k * (err - x)
            p *= 1.0 - k
        state[day] = x
    b = pd.Series(state).reindex(g["issue_day"] - pd.Timedelta(days=1)).to_numpy()
    return pd.Series(g["raw CAMS"].to_numpy() * np.exp(-b), index=g.index)


def climatology(t: pd.DataFrame) -> pd.Series:
    """Training period day-of-year mean (31 day window) per station and pollutant."""
    tr = t[tm.between(t, tm.TRAIN) & (t["lead_day"] == 1)].drop_duplicates(["station", "pollutant", "target_day"])
    out = pd.Series(np.nan, index=t.index)
    for (st, pol), g in tr.groupby(["station", "pollutant"]):
        doy = g["target_day"].dt.dayofyear.to_numpy()
        v = g["obs"].to_numpy()
        clim = np.full(367, np.nan)
        for d in range(1, 367):
            dist = np.minimum(np.abs(doy - d), 366 - np.abs(doy - d))
            sel = (dist <= 15) & np.isfinite(v)
            if sel.sum() >= 10:
                clim[d] = v[sel].mean()
        m = (t["station"] == st) & (t["pollutant"] == pol)
        out.loc[m] = clim[t.loc[m, "target_day"].dt.dayofyear.to_numpy()]
    return out


def standard_metrics(p: pd.DataFrame, methods: list[str]) -> pd.DataFrame:
    rows = []
    for (pol, lead), g in p.groupby(["pollutant", "lead_day"]):
        for m in methods:
            per = []
            for _, s in g.groupby("station"):
                s = s.dropna(subset=["obs", m])
                if len(s) < 30:
                    continue
                d = s[m] - s["obs"]
                per.append({"bias": d.mean(), "rmse": np.sqrt((d ** 2).mean()), "mae": d.abs().mean(),
                            "r": np.corrcoef(s[m], s["obs"])[0, 1]})
            if per:
                rows.append({"pollutant": pol, "lead_day": lead, "method": m, "series": len(per),
                             **pd.DataFrame(per).mean().to_dict()})
    return pd.DataFrame(rows)


def main() -> None:
    obs = tm.load_obs()
    obs_day, pers = tm.observed(obs)
    t = tm.build_table(obs_day, pers, tm.cams_daily())
    t["raw CAMS"] = t["raw_cams"]
    everyone = pd.Series(True, index=t.index)

    ref_full = add_references(t, tm.between(t, tm.TRAIN))
    ref_full["log Kalman filter"] = np.nan
    for _, g in ref_full.groupby(["station", "pollutant", "lead_day"]):
        ref_full.loc[g.index, "log Kalman filter"] = log_kalman(g)
    ref_full["climatology"] = climatology(ref_full)

    # test year: frozen predictions plus the new references, identical days
    pred = pd.read_csv(tm.OUT / "predictions.csv", parse_dates=["issue_day", "target_day"])
    pred = pred[pred["run"] == "pooled"]
    keys = ["station", "pollutant", "lead_day", "issue_day"]
    pred = pred.merge(ref_full[keys + ["log Kalman filter", "climatology"]], on=keys, how="left")
    frozen = tm.ALL_METHODS + ["operational"]
    new = ["log Kalman filter", "climatology"]
    methods = frozen + new
    pred = pred.dropna(subset=["obs"] + methods)

    summary = verification.skill_summary(pred, methods)
    agg = verification.aggregate_test(pred, methods, [
        ("log Kalman filter", "CAMS Kalman filter"),
        ("model", "log Kalman filter"),
        ("linear MOS", "log Kalman filter"),
        ("operational", "log Kalman filter"),
        ("model", "linear MOS"),
        ("persistence", "climatology"),
        ("CAMS Kalman filter", "climatology"),
    ])
    metrics = standard_metrics(pred, methods)

    # static 2024 fits scored by month against the adaptive Kalman filter
    stat, _ = tm.train_and_predict(t, everyone, "static 2024", tm.SELECT_TRAIN, STATIC_PERIOD)
    ref_sel = add_references(t, tm.between(t, tm.SELECT_TRAIN))
    stat = tm.add_reference_columns(stat[stat["station"].isin(tm.PILOTS)], ref_sel)
    stat = stat.dropna(subset=["obs", "model", "linear MOS", "CAMS Kalman filter", "persistence"])
    stat["month"] = stat["target_day"].dt.to_period("M").astype(str)
    monthly = []
    for (month, pol), g in stat.groupby(["month", "pollutant"]):
        mae = {m: (g[m] - g["obs"]).abs().mean() for m in ["model", "linear MOS", "CAMS Kalman filter", "persistence", "raw CAMS"]}
        monthly.append({"month": month, "pollutant": pol, "rows": len(g), **mae,
                        "cams_bias": (g["raw CAMS"] - g["obs"]).mean()})
    monthly = pd.DataFrame(monthly)
    monthly["model_minus_kalman"] = monthly["model"] - monthly["CAMS Kalman filter"]
    monthly["mos_minus_kalman"] = monthly["linear MOS"] - monthly["CAMS Kalman filter"]

    # same season, one year apart: 13 Nov to 28 Feb after each upgrade, and 1 Sep to 12 Nov before it
    windows = []
    for year in (2024, 2025):
        for label, a, b in (("before", f"{year}-09-01", f"{year}-11-12"), ("after", f"{year}-11-13", f"{year + 1}-02-28")):
            g = stat[(stat["target_day"] >= a) & (stat["target_day"] <= b)]
            for pol, h in g.groupby("pollutant"):
                windows.append({"upgrade": "U9" if year == 2024 else "U10", "window": label, "from": a, "to": b,
                                "pollutant": pol, "rows": len(h),
                                **{m: (h[m] - h["obs"]).abs().mean() for m in ["model", "linear MOS", "CAMS Kalman filter"]},
                                "cams_bias": (h["raw CAMS"] - h["obs"]).mean()})
    windows = pd.DataFrame(windows)

    OUT.mkdir(parents=True, exist_ok=True)
    summary.round(3).to_csv(OUT / "skill_summary_extra.csv", index=False)
    agg.round(3).to_csv(OUT / "aggregate_test_extra.csv", index=False)
    metrics.round(3).to_csv(OUT / "standard_metrics.csv", index=False)
    monthly.round(3).to_csv(OUT / "static_fit_by_month.csv", index=False)
    windows.round(3).to_csv(OUT / "upgrade_windows.csv", index=False)
    write_doc()
    pd.set_option("display.width", 250)
    print(agg.round(2).to_string(index=False))


def _table(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False))


def write_doc() -> None:
    agg = pd.read_csv(OUT / "aggregate_test_extra.csv")
    met = pd.read_csv(OUT / "standard_metrics.csv")
    win = pd.read_csv(OUT / "upgrade_windows.csv")
    mon = pd.read_csv(OUT / "static_fit_by_month.csv")
    a = agg.assign(**{"95 % interval": agg["ci_low_pct"].round(1).astype(str) + " to " + agg["ci_high_pct"].round(1).astype(str)})
    a = a[["pollutant", "method", "against", "series", "skill_gain_pct", "95 % interval", "clear"]]
    a = a.rename(columns={"skill_gain_pct": "gain (skill points)"}).round(1)
    a["clear"] = a["clear"].map({True: "yes", False: "no"})
    m = met[met["lead_day"] == 1].copy()
    m = m[["pollutant", "method", "series", "bias", "rmse", "mae", "r"]].round(2)
    w = win[["upgrade", "window", "from", "to", "pollutant", "model", "linear MOS", "CAMS Kalman filter"]].round(2)
    mm = mon.groupby("month")[["model_minus_kalman", "mos_minus_kalman"]].mean().round(2).reset_index()
    text = f"""# Checks added after the third independent review

Generated by `pipeline/extra_references.py`. Do not edit by hand. None of these checks changes the frozen forecast (`docs/08-frozen-protocol.md`). New references are scored beside the frozen methods on the same test year days, as the protocol allows.

## 1. Two more reference forecasts

- **Log Kalman filter.** The Kalman filter bias correction on the log scale, so CAMS is multiplied by a ratio instead of shifted by an offset. Same variance ratio (0.06), not tuned.
- **Climatology.** The mean observed value for the same station, pollutant and day of year (31 day window) in the training period.

Paired 7 day block bootstrap, test year, in points of skill against persistence. Positive means the first method is better.

{_table(a)}

The ratio correction is clearly worse than the additive Kalman filter for NO2, PM10 and PM2.5, and better only for ozone. Where CAMS is weakly correlated with the observations, multiplying it by a large ratio also multiplies its day to day errors. The additive Kalman filter therefore stays the strong reference, and the gains reported against it stand. Persistence and the Kalman filter both beat climatology clearly, except for PM2.5, where all three are about equal.

## 2. Standard metrics, lead +1 d

Means over the series of each pollutant. Bias is forecast minus observed, in µg/m³. r is the Pearson correlation.

{_table(m)}

For PM2.5, raw CAMS has a high correlation (about 0.8) but a day to day range about twice the observed one. A regression slope fixes this, an offset or a ratio does not, which is why the linear MOS wins for PM2.5.

## 3. CAMS system upgrades

The CAMS European system changed on 13 November 2024 (U9) and 13 November 2025 (U10). The model and linear MOS fitted on 2024 only (the selection fit) are scored without refitting from January 2025 to November 2026, against the adaptive Kalman filter. MAE in µg/m³, pilot series.

{_table(w)}

Monthly mean of model minus Kalman and linear MOS minus Kalman (negative means the static fit is better):

{_table(mm)}

There is no sharp break at either upgrade date. In the winter after U10 (December 2025 to January 2026) the static fits kept about 1 to 2 µg/m³ less of their advantage over the Kalman filter than in the winter after U9 (January to February 2025). This fits a change in the CAMS input, but season and upgrade fall on the same date each year, so the cause cannot be separated. Refitting on a rolling window after each upgrade is part of the next model version.
"""
    (tm.ROOT / "docs" / "09-third-review-checks.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
