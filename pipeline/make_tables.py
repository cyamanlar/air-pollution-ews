# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Write the result tables of the article and model card from the score files.

Every number in docs/tables.md comes from data/processed/, so the documents
can be checked against one run.

Example:
    python pipeline/make_tables.py
"""
import pandas as pd

from config import PROCESSED, ROOT

M = PROCESSED / "model"
A = PROCESSED / "alerts"
OUT = ROOT / "docs" / "tables.md"
NAME = {"pm25": "PM2.5", "pm10": "PM10", "no2": "NO2", "o3": "O3"}
SHORT = {"persistence": "persistence", "raw CAMS": "raw CAMS", "CAMS bias corrected": "bias corrected",
         "CAMS Kalman filter": "Kalman filter", "linear MOS": "linear MOS", "model": "model",
         "operational": "selected method"}
LABEL = {k: (v[0].upper() + v[1:]) if not v.startswith("raw") else "Raw CAMS" for k, v in SHORT.items()}
ORDER = ["SIM Sultangazi", "İBB Sultangazi 1", "İBB Sultangazi 2", "SIM Ümraniye", "İBB Ümraniye 1"]
REFS = ["persistence", "raw CAMS", "CAMS bias corrected", "CAMS Kalman filter", "linear MOS"]


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def sort(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["_s"] = df["station"].map({s: i for i, s in enumerate(ORDER)})
    df["_p"] = df["pollutant"].map({p: i for i, p in enumerate(NAME)})
    return df.sort_values(["_s", "_p", "lead_day"]).drop(columns=["_s", "_p"])


def main() -> None:
    sc = pd.read_csv(M / "scores.csv")
    sk = pd.read_csv(M / "skill_check.csv")
    ss = pd.read_csv(M / "skill_summary.csv")
    ag = pd.read_csv(M / "aggregate_test.csv")
    hv = pd.read_csv(M / "high_values.csv")
    st = pd.read_csv(M / "stratified.csv")
    ver = pd.read_csv(A / "verification.csv")
    pooled = sc[sc["run"] == "pooled"]
    out = []

    # Table 1: reference MAE per lead
    for lead in (1, 2):
        p = pooled[pooled["lead_day"] == lead].pivot_table(index=["station", "pollutant"], columns="method",
                                                          values="mae").reset_index()
        days = pooled[(pooled["lead_day"] == lead) & (pooled["method"] == "persistence")][
            ["station", "pollutant", "days", "obs_mean"]]
        p = sort(p.merge(days, on=["station", "pollutant"]).assign(lead_day=lead))
        t = pd.DataFrame({"Station": p["station"], "Pollutant": p["pollutant"].map(NAME), "Days": p["days"],
                          "Observed mean": p["obs_mean"].round(1)})
        for m in REFS:
            t[LABEL[m]] = p[m].round(2)
        t["Best"] = p[REFS].idxmin(axis=1).map(SHORT)
        out.append(f"## Table 1, lead +{lead} d. Reference forecasts, test year MAE (µg/m³)\n\n" + md(t))

    # Table 2 and 3: model against references
    for run in ("pooled", "pilots held out"):
        k = sort(sk[sk["run"] == run])

        def verdict(r):
            if r["clearly_better"]:
                return "clearly better"
            if r["clearly_worse"]:
                return "clearly worse"
            return "better, not clear" if r["mae_model"] < r["mae_best_reference"] else "worse, not clear"
        t = pd.DataFrame({"Station": k["station"], "Pollutant": k["pollutant"].map(NAME),
                          "Lead": "+" + k["lead_day"].astype(str) + " d",
                          "Better of persistence and raw CAMS": k["best_of_two"].map(SHORT) + " " + k["mae_best_of_two"].round(2).astype(str),
                          "Clearly better than it": k["clearly_better_than_two"].map({True: "yes", False: "no"}),
                          "Best reference": k["best_reference"].map(SHORT),
                          "Best reference MAE": k["mae_best_reference"].round(2),
                          "Model MAE": k["mae_model"].round(2),
                          "Model against best reference": k.apply(verdict, axis=1)})
        if run == "pooled":
            t["Method chosen on 2025"] = k["use"].map(SHORT).to_numpy()
            t["Chosen method MAE"] = k["mae_operational"].round(2).to_numpy()
        out.append(f"## Table 2/3, {run}. Model against the reference forecasts\n\n" + md(t))
        out.append(f"Summary ({run}): beats persistence and raw CAMS in {int((k['mae_model'] < k['mae_best_of_two']).sum())} of {len(k)}, "
                   f"clearly in {int(k['clearly_better_than_two'].sum())}. Lowest MAE of all six in {int(k['beats_all_references'].sum())}, "
                   f"clearly better than the best reference in {int(k['clearly_better'].sum())}, clearly worse in {int(k['clearly_worse'].sum())}.")

    # Table 4: skill scores
    a = ss[ss["pollutant"] == "all"].pivot(index="method", columns="reference", values="skill_pct")
    mae = pooled.pivot_table(index=["station", "pollutant", "lead_day"], columns="method", values="mae")
    mae["operational"] = sk[sk["run"] == "pooled"].set_index(["station", "pollutant", "lead_day"])["mae_operational"]
    t = pd.DataFrame({"Method": [SHORT[m] for m in a.index],
                      "Mean skill vs persistence (%)": a["persistence"].round(1).to_numpy(),
                      "Mean skill vs Kalman filter (%)": a["CAMS Kalman filter"].round(1).to_numpy(),
                      "Mean MAE, 24 series (µg/m³)": [round(mae[m].mean(), 2) for m in a.index]})
    t = t.sort_values("Mean skill vs persistence (%)", ascending=False)
    out.append("## Table 4. Overall skill (pooled run, 24 series)\n\n" + md(t))

    k = ss[(ss["reference"] == "CAMS Kalman filter") & (ss["pollutant"] != "all")]
    piv = k.pivot_table(index=["pollutant", "lead_day"], columns="method", values="skill_pct").reset_index()
    t = pd.DataFrame({"Pollutant": piv["pollutant"].map(NAME), "Lead": "+" + piv["lead_day"].astype(str) + " d",
                      "Series": k.groupby(["pollutant", "lead_day"])["series"].first().to_numpy()})
    for m in ("model", "linear MOS", "operational"):
        t[LABEL[m]] = piv[m].round(1)
    out.append("## Table 4b. Skill against the Kalman filter by pollutant (%)\n\n" + md(t))

    g = ag.copy()
    t = pd.DataFrame({"Pollutant": g["pollutant"].map(lambda x: NAME.get(x, "all")), "Method": g["method"].map(SHORT),
                      "Against": g["against"].map(SHORT), "Series": g["series"],
                      "Gain (skill points)": g["skill_gain_pct"].round(1),
                      "95 % interval": g["ci_low_pct"].round(1).astype(str) + " to " + g["ci_high_pct"].round(1).astype(str),
                      "Clear": g["clear"].map({True: "yes", False: "no"})})
    out.append("## Table 4c. Paired block bootstrap of skill differences (points of skill against persistence)\n\n" + md(t))

    # seasons
    s = st[st["stratum"] != "all days"].groupby(["stratum", "method"])["mae"].mean().unstack().round(2)
    s = s[[c for c in ["operational", "model", "CAMS Kalman filter", "linear MOS", "persistence"] if c in s]]
    s.columns = [SHORT[c] for c in s.columns]
    out.append("## Table 5a. Mean MAE by season (µg/m³)\n\n" + md(s.reset_index().rename(columns={"stratum": "Season"})))

    # high values
    h = hv[hv["method"].isin(REFS + ["model", "operational"])]
    rows = []
    for (lead, m), x in h.groupby(["lead_day", "method"]):
        hits, mi, fa = x["hits"].sum(), x["misses"].sum(), x["false_alarms"].sum()
        rows.append({"Lead": f"+{lead} d", "Method": SHORT[m], "Mean twAE": round(x["twae"].mean(), 2),
                     "Events": int(hits + mi), "Hits": int(hits), "False alarms": int(fa),
                     "POD": round(hits / (hits + mi), 2), "FAR": round(fa / (hits + fa), 2),
                     "Mean SEDI": round(x["sedi"].mean(), 2)})
    t = pd.DataFrame(rows).sort_values(["Lead", "Mean twAE"])
    pin = hv[hv["method"] == "model q90 (pinball)"].groupby("lead_day")["pinball_q90"].mean().round(2)
    out.append("## Table 5b. High values above the training period 90th percentile (24 series summed)\n\n" + md(t)
               + f"\n\nModel 90 % quantile, mean pinball loss: +1 d {pin.get(1)}, +2 d {pin.get(2)}.")

    # alerts
    v = ver[(ver["event"] == "level 2 or higher") & (ver["lead_day"] == 1)]
    t = pd.DataFrame({"District": v["district"], "Forecast": v["forecast"], "Rule": v["rule"],
                      "Event days": v["event_days"], "Hits": v["hits"], "Misses": v["misses"],
                      "False alarms": v["false_alarms"],
                      "POD (95 % interval)": v["pod"].round(2).astype(str) + " (" + v["pod_ci_low"].round(2).astype(str) + " to " + v["pod_ci_high"].round(2).astype(str) + ")",
                      "FAR (95 % interval)": v["far"].round(2).astype(str) + " (" + v["far_ci_low"].round(2).astype(str) + " to " + v["far_ci_high"].round(2).astype(str) + ")",
                      "SEDI": v["sedi"].round(2)}).sort_values(["District", "Forecast", "Rule"])
    out.append("## Table 6. Level 2 or higher push alert, lead +1 d, district\n\n" + md(t))

    OUT.write_text("# Result tables (generated by pipeline/make_tables.py, do not edit by hand)\n\n" + "\n\n".join(out) + "\n",
                   encoding="utf-8")
    print(OUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
