"""Turn forecasts into draft alert levels and test them on the test year (step 7).

DRAFT, PENDING CLINICAL REVIEW. The levels and messages are taken from
published guidance (WHO global air quality guidelines 2021 and the European
Air Quality Index of the European Environment Agency). They have not been
checked by a clinician and must not be used to advise patients yet.

Levels (daily values in ug/m3, O3 as highest 8 hour mean). A level starts
above the given value. The worst pollutant sets the level.

    level 0  Low        at or below the WHO 2021 24 hour guideline level
    level 1  Moderate   above the WHO guideline (European index "moderate")
    level 2  High       European index "poor"
    level 3  Very high  European index "very poor" or "extremely poor"

                PM2.5   PM10   NO2   O3
    level 1 >     15     45    25   100
    level 2 >     50    120    60   120
    level 3 >     90    195   100   160

The European index bands are defined on hourly values. Here they are used on
daily values, which are lower than the hourly peaks of the same day. This is
one of the questions for the clinician.

Forecast per series (station, pollutant, lead): the step 6 model where it
clearly beat the better baseline in the test year, otherwise the better
baseline (see docs/06-model-card.md). A district takes the highest level of
its stations.

Inputs:  data/processed/model/predictions.csv, skill_check.csv
Outputs in data/processed/alerts/:
    district_days.csv   forecast and observed level per district, day, lead
    frequency.csv       share of days at each level
    verification.csv    hits, misses and false alarms for level 1+ and 2+

Example:
    python pipeline/alert_rules.py
"""
import numpy as np
import pandas as pd

from config import PROCESSED

IN = PROCESSED / "model"
OUT = PROCESSED / "alerts"
LEVELS = {  # lower limits (exclusive) of levels 1, 2 and 3
    "pm25": (15, 50, 90),
    "pm10": (45, 120, 195),
    "no2": (25, 60, 100),
    "o3": (100, 120, 160),
}
NAMES = {0: "Low", 1: "Moderate", 2: "High", 3: "Very high"}
DISTRICT = {"Sultangazi": "Sultangazi", "Ümraniye": "Ümraniye"}


def level(values: pd.Series, pol: str) -> pd.Series:
    lv = np.digitize(values.to_numpy(dtype=float), LEVELS[pol], right=True).astype(float)
    return pd.Series(np.where(np.isfinite(values), lv, np.nan), index=values.index)


def chosen_forecast(pred: pd.DataFrame, skill: pd.DataFrame) -> pd.DataFrame:
    sk = skill[skill["run"] == "pooled"].copy()
    sk["use"] = np.where(sk["clearly_better"], "model", sk["best_baseline"])
    p = pred[pred["run"] == "pooled"].merge(sk[["station", "pollutant", "lead_day", "use"]],
                                           on=["station", "pollutant", "lead_day"])
    p["forecast"] = np.select([p["use"] == "model", p["use"] == "persistence"],
                              [p["model"], p["persistence"]], p["raw CAMS"])
    # upper end of the 80 % interval where the model is used, else the forecast itself
    p["forecast_upper"] = np.where(p["use"] == "model", p["upper80"], p["forecast"])
    return p


def main() -> None:
    pred = pd.read_csv(IN / "predictions.csv", parse_dates=["issue_day", "target_day"])
    skill = pd.read_csv(IN / "skill_check.csv")
    p = chosen_forecast(pred, skill)
    p = p.dropna(subset=["obs", "persistence", "raw CAMS", "model"])  # same days as the scores
    for col, src in (("level_fc", "forecast"), ("level_obs", "obs"), ("level_upper", "forecast_upper")):
        p[col] = np.nan
        for pol in LEVELS:
            m = p["pollutant"] == pol
            p.loc[m, col] = level(p.loc[m, src], pol)
    p["district"] = p["station"].str.extract("(Sultangazi|Ümraniye)")[0]
    keys = ["district", "lead_day", "target_day"]
    d = p.groupby(keys).agg(level_fc=("level_fc", "max"), level_obs=("level_obs", "max"),
                            level_upper=("level_upper", "max"), series=("pollutant", "size")).reset_index()
    # which pollutant drives the observed level
    top = p.sort_values("level_obs").groupby(keys).tail(1)[keys + ["pollutant"]]
    d = d.merge(top.rename(columns={"pollutant": "worst_obs_pollutant"}), on=keys)
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / "district_days.csv", index=False)

    rows = []
    for (dist, lead), g in d.groupby(["district", "lead_day"]):
        for lv in range(4):
            rows.append({"district": dist, "lead_day": lead, "level": f"{lv} {NAMES[lv]}", "days": len(g),
                         "share_forecast": (g["level_fc"] == lv).mean(), "share_observed": (g["level_obs"] == lv).mean()})
    freq = pd.DataFrame(rows)
    freq.round(3).to_csv(OUT / "frequency.csv", index=False)

    ver = []
    for (dist, lead), g in d.groupby(["district", "lead_day"]):
        for k in (1, 2):
            for rule, col in (("median forecast", "level_fc"), ("upper 80 % bound", "level_upper")):
                fc = g[col] >= k
                ob = g["level_obs"] >= k
                h, mi, fa = int((fc & ob).sum()), int((~fc & ob).sum()), int((fc & ~ob).sum())
                ver.append({"district": dist, "lead_day": lead, "event": f"level {k} or higher", "rule": rule,
                            "days": len(g), "event_days": int(ob.sum()), "warning_days": int(fc.sum()),
                            "hits": h, "misses": mi, "false_alarms": fa,
                            "pod": h / (h + mi) if h + mi else np.nan,
                            "far": fa / (h + fa) if h + fa else np.nan,
                            "csi": h / (h + mi + fa) if h + mi + fa else np.nan})
    ver = pd.DataFrame(ver)
    ver.round(3).to_csv(OUT / "verification.csv", index=False)
    pd.set_option("display.width", 220)
    print(freq.round(3).to_string(index=False))
    print(ver.round(2).to_string(index=False))
    print(d.groupby(["district", "lead_day"])["worst_obs_pollutant"].value_counts(normalize=True).round(2))


if __name__ == "__main__":
    main()
