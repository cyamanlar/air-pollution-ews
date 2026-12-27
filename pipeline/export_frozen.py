# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Write the frozen forecast settings as small public files (models/frozen/).

The frozen protocol (docs/08-frozen-protocol.md) names fitted models and a
method choice per series. They used to exist only as local, unpublished files.
This script stores them in plain formats so that anyone can check the freeze
and so that the daily live forecast can run without scikit-learn:

    models/frozen/<pollutant>_day<lead>_<median|lower|upper>.npz
        gradient boosting trees (see tree_export.py), fitted on 1 Jan 2024 to
        30 Sep 2025, all 12 stations
    models/frozen/conformal.json
        conformal widening of the 80 % interval per pollutant and lead
    models/frozen/linear_mos.json
        intercept and slopes (persistence, raw CAMS) per pilot series, fitted
        on the same training period
    models/frozen/selection.csv
        the method used per pilot series (chosen on January to November 2025)
    models/frozen/features.json
        the model input order

It refits nothing new: the models are refitted with the frozen settings and
seed, and the script stops if their test year forecasts differ from
data/processed/model/predictions.csv.

Example:
    python pipeline/export_frozen.py
"""
import json

import joblib
import numpy as np
import pandas as pd

import train_model as tm
import tree_export
from reference_forecasts import add_references

OUT = tm.ROOT / "models" / "frozen"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    obs = tm.load_obs()
    obs_day, pers = tm.observed(obs)
    t = tm.build_table(obs_day, pers, tm.cams_daily())
    t["raw CAMS"] = t["raw_cams"]
    everyone = pd.Series(True, index=t.index)
    pred, fitted = tm.train_and_predict(t, everyone, "pooled")

    frozen = pd.read_csv(tm.OUT / "predictions.csv", parse_dates=["issue_day", "target_day"])
    frozen = frozen[frozen["run"] == "pooled"]
    keys = ["station", "pollutant", "lead_day", "issue_day"]
    chk = pred.merge(frozen[keys + ["model"]], on=keys, suffixes=("", "_frozen"))
    diff = float((chk["model"] - chk["model_frozen"]).abs().max())
    if not diff < 1e-3:
        raise SystemExit(f"refitted model differs from the frozen forecasts by {diff}")

    conformal, worst = {}, 0.0
    usable = t["persistence"].notna() & t["cams_own"].notna()
    for (pol, lead), f in fitted.items():
        g = t[usable & (t["pollutant"] == pol) & (t["lead_day"] == lead)]
        X = g[tm.FEATURES].to_numpy(dtype=float)
        for part in ("median", "lower", "upper"):
            path = OUT / f"{pol}_day{lead}_{part}.npz"
            worst = max(worst, tree_export.check(f[part], X, path))
        conformal[f"{pol}_day{lead}"] = f["conformal_q"]
    if not worst < 1e-9:
        raise SystemExit(f"stored trees differ from scikit-learn by {worst}")

    ref = add_references(t, tm.between(t, tm.TRAIN))
    mos = {}
    for (st, pol, lead), g in ref[ref["station"].isin(tm.PILOTS)].groupby(["station", "pollutant", "lead_day"]):
        cols = ["persistence", "raw CAMS"]
        fit = g[tm.between(g, tm.TRAIN) & g[cols].notna().all(axis=1) & g["obs"].notna()]
        if len(fit) < 60:
            continue
        a = np.column_stack([np.ones(len(fit)), fit[cols].to_numpy(dtype=float)])
        coef, *_ = np.linalg.lstsq(a, fit["obs"].to_numpy(dtype=float), rcond=None)
        mos[f"{st}|{pol}|{lead}"] = [float(c) for c in coef]

    (OUT / "conformal.json").write_text(json.dumps(conformal, indent=1))
    (OUT / "linear_mos.json").write_text(json.dumps(mos, indent=1, ensure_ascii=False))
    (OUT / "features.json").write_text(json.dumps(tm.FEATURES))
    sel = pd.read_csv(tm.OUT / "selection.csv")[["station", "pollutant", "lead_day", "use"]]
    sel.to_csv(OUT / "selection.csv", index=False)
    print(f"model check {diff:.2e}, tree check {worst:.2e}, {len(mos)} MOS series")


if __name__ == "__main__":
    main()
