"""Train and test the day +1 and day +2 forecast model (step 6).

The model corrects the CAMS forecast with recent station measurements. It is
one gradient boosting model per pollutant and lead day, shared by all
training stations (no station identity is used, so it can be applied to a
station it has never seen).

Set-up (same as the baselines in baselines.py):
    issue time      08 UTC every day
    targets         Istanbul calendar days +1 and +2
    daily value     mean for PM2.5, PM10 and NO2, highest 8 hour mean for O3
    training        1 Jan 2024 to 30 Sep 2025
    calibration     1 Oct to 30 Nov 2025 (prediction intervals)
    test year       1 Dec 2025 to 30 Nov 2026 (never used for fitting)

Inputs per station, issue day and lead day (all known at issue time):
    CAMS daily forecast for the target day (all four pollutants)
    CAMS daily forecast for the issue day, and the expected change
    persistence (mean of the last 24 measured hours, O3: yesterday's MDA8)
    measured daily values of the last three days
    calendar (weekday and season of the target day)

The model predicts the change from persistence. It uses the absolute error
loss, so it predicts the median, which is what the MAE rewards. The 80 %
prediction interval comes from two quantile models (10 % and 90 %) that are
widened or narrowed on the calibration period (conformalized quantile
regression).

Two runs are made:
    pooled          all training stations, pilot stations included
    pilots held out the pilot districts (Sultangazi and Umraniye) are
                    removed from training, to see how the model does at
                    stations it has never seen

Inputs:
    data/processed/stations_sim.parquet
    data/raw/ibb/hourly_*.parquet, stations.csv
    data/processed/cams_forecast_at_points.csv.gz
Outputs:
    data/processed/model/predictions.csv   test year forecasts of all methods
    data/processed/model/scores.csv        scores per station, pollutant, lead
    data/processed/model/skill_check.csv   model against the better baseline
    data/processed/model/intervals.csv     interval coverage in the test year
    models/<pollutant>_day<lead>.joblib    fitted models (training period only)

Example:
    python pipeline/train_model.py
"""
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from config import PROCESSED, RAW, ROOT, TURKEY_UTC_OFFSET_HOURS

OUT = PROCESSED / "model"
MODELS = ROOT / "models"
LOCAL = pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)
ISSUE_HOUR_UTC = 8
MIN_HOURS = 18
POLLUTANTS = ["pm25", "pm10", "no2", "o3"]
LEADS = {1: (21, 44), 2: (45, 68)}
TODAY_LEADS = (0, 20)  # 03 to 24 Istanbul time on the issue day
THRESHOLD = {"pm25": 15, "pm10": 45, "no2": 25, "o3": 100}
TRAIN = ("2024-01-01", "2025-09-30")
CALIB = ("2025-10-01", "2025-11-30")
TEST = ("2025-12-01", "2026-11-30")
SEED = 0

# Stations. "cams_point" names the municipality station whose CAMS grid cell
# is used. SIM exports carry no coordinates, so each SIM station uses the
# nearest municipality station in the same or the next district (to be
# replaced by the true coordinates).
STATIONS = [
    {"station": "SIM Sultangazi", "source": "sim", "id": "sim-istanbul-sultangazi-mthm", "cams_point": "Sultangazi 1", "pilot": True},
    {"station": "SIM Ümraniye", "source": "sim", "id": "sim-istanbul-umraniye-mthm", "cams_point": "Ümraniye 1", "pilot": True},
    {"station": "İBB Ümraniye 1", "source": "ibb", "id": "Ümraniye 1", "cams_point": "Ümraniye 1", "pilot": True},
    {"station": "İBB Sultangazi 1", "source": "ibb", "id": "Sultangazi 1", "cams_point": "Sultangazi 1", "pilot": True},
    {"station": "İBB Sultangazi 2", "source": "ibb", "id": "Sultangazi 2", "cams_point": "Sultangazi 2", "pilot": True},
    {"station": "SIM Arnavutköy", "source": "sim", "id": "sim-istanbul-arnavutkoy", "cams_point": "Arnavutköy", "pilot": False},
    {"station": "SIM Kağıthane", "source": "sim", "id": "sim-istanbul-kagithane-mthm", "cams_point": "Kağıthane 1", "pilot": False},
    {"station": "SIM Kandilli", "source": "sim", "id": "sim-istanbul-kandilli-mthm", "cams_point": "Kandilli 1", "pilot": False},
    {"station": "SIM Üsküdar", "source": "sim", "id": "sim-istanbul-uskudar-mthm", "cams_point": "Üsküdar 1", "pilot": False},
    {"station": "SIM Şirinevler", "source": "sim", "id": "sim-istanbul-sirinevler-mthm", "cams_point": "Yenibosna", "pilot": False},
    {"station": "SIM Fikirtepe", "source": "sim", "id": "sim-istanbul-fikirtepe-mthm", "cams_point": "Kadıköy", "pilot": False},
    {"station": "SIM Sultanbeyli", "source": "sim", "id": "sim-istanbul-sultanbeyli-mthm", "cams_point": "Sancaktepe", "pilot": False},
]
PILOTS = [s["station"] for s in STATIONS if s["pilot"]]


# ---------------------------------------------------------------- data

def load_obs() -> pd.DataFrame:
    frames = []
    sim = pd.read_parquet(PROCESSED / "stations_sim.parquet")
    ibb_meta = pd.read_csv(RAW / "ibb" / "stations.csv")
    for s in STATIONS:
        if s["source"] == "sim":
            d = sim[sim["station_id"] == s["id"]]
        else:
            sid = ibb_meta.loc[ibb_meta["Name"] == s["id"], "Id"].iloc[0]
            d = pd.read_parquet(RAW / "ibb" / f"hourly_{sid}.parquet")
        d = d[d["pollutant"].isin(POLLUTANTS)][["time_utc", "pollutant", "value"]].copy()
        d["station"] = s["station"]
        frames.append(d)
    obs = pd.concat(frames, ignore_index=True)
    obs["time_utc"] = pd.to_datetime(obs["time_utc"], utc=True)
    obs.loc[obs["value"] < 0, "value"] = np.nan
    return obs.drop_duplicates(["station", "pollutant", "time_utc"])


def daily_from_matrix(m: np.ndarray, pol: str) -> np.ndarray:
    """Daily values from a (days x 24) matrix of hourly values."""
    n = np.isfinite(m).sum(axis=1)
    if pol == "o3":
        r = pd.DataFrame(m.T).rolling(8, min_periods=6).mean().to_numpy().T
        with np.errstate(all="ignore"):
            v = np.where(np.isfinite(r).any(axis=1), np.nanmax(np.where(np.isfinite(r), r, -np.inf), axis=1), np.nan)
    else:
        with np.errstate(all="ignore"):
            v = np.nanmean(m, axis=1)
    return np.where(n >= MIN_HOURS, v, np.nan)


def observed(obs: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Daily observed values and persistence per station, pollutant and day."""
    days_out, pers_out = [], []
    for (st, pol), g in obs.groupby(["station", "pollutant"]):
        s = g.set_index("time_utc")["value"].sort_index()
        full = pd.date_range(s.index.min().floor("D"), s.index.max().ceil("D"), freq="h", tz="UTC")
        s = s.reindex(full)
        loc = s.copy()
        loc.index = (loc.index + LOCAL).tz_localize(None)
        day = loc.index.normalize()
        m = pd.DataFrame({"v": loc.to_numpy(), "day": day, "h": loc.index.hour}).pivot_table(
            index="day", columns="h", values="v", aggfunc="first", dropna=False).reindex(columns=range(24))
        dv = pd.Series(daily_from_matrix(m.to_numpy(dtype=float), pol), index=m.index)
        days_out.append(pd.DataFrame({"station": st, "pollutant": pol, "day": dv.index, "obs": dv.to_numpy()}))
        # persistence at issue day d: 24 h ending 08 UTC (O3: MDA8 of local day d-1)
        if pol == "o3":
            p = dv.copy()
            p.index = p.index + pd.Timedelta(days=1)
        else:
            roll = s.rolling(24, min_periods=MIN_HOURS).mean()
            p = roll[roll.index.hour == ISSUE_HOUR_UTC - 1]  # window 08 UTC d-1 .. 07 UTC d
            p.index = p.index.tz_localize(None).normalize()
        pers_out.append(pd.DataFrame({"station": st, "pollutant": pol, "issue_day": p.index, "persistence": p.to_numpy()}))
    return pd.concat(days_out, ignore_index=True), pd.concat(pers_out, ignore_index=True)


def cams_daily() -> pd.DataFrame:
    """CAMS daily values per CAMS point, run day and window (today, +1, +2)."""
    cams = pd.read_csv(PROCESSED / "cams_forecast_at_points.csv.gz", parse_dates=["run_date"])
    points = {s["cams_point"] for s in STATIONS}
    cams = cams[cams["station"].isin(points)]
    windows = {0: TODAY_LEADS, **LEADS}
    rows = []
    for (pt, run), g in cams.groupby(["station", "run_date"]):
        g = g.set_index("lead_h")
        rec = {"cams_point": pt, "issue_day": run}
        for w, (a, b) in windows.items():
            part = g.reindex(range(a, b + 1))
            for pol in POLLUTANTS:
                v = part[pol].to_numpy(dtype=float)
                m = np.full((1, 24), np.nan)
                m[0, : len(v)] = v
                if w == 0:  # issue day has only 21 hours from this run
                    rec[f"c{w}_{pol}"] = np.nanmax(pd.Series(v).rolling(8, min_periods=6).mean()) if pol == "o3" else np.nanmean(v)
                else:
                    rec[f"c{w}_{pol}"] = daily_from_matrix(m, pol)[0]
        rows.append(rec)
    return pd.DataFrame(rows)


def build_table(obs_day: pd.DataFrame, pers: pd.DataFrame, cams: pd.DataFrame) -> pd.DataFrame:
    """One row per station, pollutant, issue day and lead day."""
    pt = pd.DataFrame(STATIONS)[["station", "cams_point"]]
    base = pers.merge(pt, on="station").merge(cams, on=["cams_point", "issue_day"], how="inner")
    od = obs_day.set_index(["station", "pollutant", "day"])["obs"]
    out = []
    for lead in LEADS:
        t = base.copy()
        t["lead_day"] = lead
        t["target_day"] = t["issue_day"] + pd.Timedelta(days=lead)
        for k in (1, 2, 3):
            idx = pd.MultiIndex.from_arrays([t["station"], t["pollutant"], t["issue_day"] - pd.Timedelta(days=k)])
            t[f"obs_lag{k}"] = od.reindex(idx).to_numpy()
        idx = pd.MultiIndex.from_arrays([t["station"], t["pollutant"], t["target_day"]])
        t["obs"] = od.reindex(idx).to_numpy()
        for pol in POLLUTANTS:
            t[f"cams_{pol}"] = t[f"c{lead}_{pol}"]
            t[f"cams_today_{pol}"] = t[f"c0_{pol}"]
        out.append(t)
    t = pd.concat(out, ignore_index=True)
    t = t.drop(columns=[c for c in t.columns if c[:2] in ("c0", "c1", "c2") and c[2] == "_"])
    # values of the forecast pollutant, so one feature list serves all models
    for name in ("cams", "cams_today"):
        t[f"{name}_own"] = np.nan
        for pol in POLLUTANTS:
            sel = t["pollutant"] == pol
            t.loc[sel, f"{name}_own"] = t.loc[sel, f"{name}_{pol}"]
    t["cams_change"] = t["cams_own"] - t["cams_today_own"]
    t["raw_cams"] = t["cams_own"]
    t["dow"] = t["target_day"].dt.dayofweek
    doy = t["target_day"].dt.dayofyear
    t["season_sin"] = np.sin(2 * np.pi * doy / 365.25)
    t["season_cos"] = np.cos(2 * np.pi * doy / 365.25)
    return t


FEATURES = (["persistence", "obs_lag1", "obs_lag2", "obs_lag3", "cams_own", "cams_today_own", "cams_change"]
            + [f"cams_{p}" for p in POLLUTANTS] + ["dow", "season_sin", "season_cos"])


# ---------------------------------------------------------------- model

def between(t: pd.DataFrame, period: tuple[str, str]) -> pd.Series:
    return (t["target_day"] >= period[0]) & (t["target_day"] <= period[1])


def fit(X, y, loss: str, quantile: float | None = None) -> HistGradientBoostingRegressor:
    m = HistGradientBoostingRegressor(loss=loss, quantile=quantile, learning_rate=0.05, max_iter=300,
                                      max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0,
                                      early_stopping=False, random_state=SEED)
    return m.fit(X, y)


def train_and_predict(t: pd.DataFrame, train_mask: pd.Series, run: str) -> tuple[pd.DataFrame, dict]:
    """Fit per pollutant and lead, return test year forecasts with intervals."""
    preds, fitted = [], {}
    usable = t["persistence"].notna() & t["cams_own"].notna()
    for (pol, lead), g in t[usable].groupby(["pollutant", "lead_day"]):
        delta = g["obs"] - g["persistence"]
        tr = g[train_mask.loc[g.index] & between(g, TRAIN) & g["obs"].notna()]
        ca = g[train_mask.loc[g.index] & between(g, CALIB) & g["obs"].notna()]
        te = g[between(g, TEST)]
        Xtr, ytr = tr[FEATURES], delta.loc[tr.index]
        med = fit(Xtr, ytr, "absolute_error")
        lo = fit(Xtr, ytr, "quantile", 0.1)
        hi = fit(Xtr, ytr, "quantile", 0.9)
        # conformal adjustment on the calibration months
        yc = delta.loc[ca.index].to_numpy()
        score = np.maximum(lo.predict(ca[FEATURES]) - yc, yc - hi.predict(ca[FEATURES]))
        n = len(score)
        q = float(np.quantile(score, min(1.0, np.ceil((n + 1) * 0.8) / n))) if n else 0.0
        base = te["persistence"].to_numpy()
        p = pd.DataFrame({
            "station": te["station"], "pollutant": pol, "lead_day": lead, "issue_day": te["issue_day"],
            "target_day": te["target_day"], "obs": te["obs"], "persistence": base, "raw CAMS": te["raw_cams"],
            "model": np.clip(base + med.predict(te[FEATURES]), 0, None),
            "lower80": np.clip(base + lo.predict(te[FEATURES]) - q, 0, None),
            "upper80": base + hi.predict(te[FEATURES]) + q, "run": run,
        })
        preds.append(p)
        fitted[(pol, lead)] = {"median": med, "lower": lo, "upper": hi, "conformal_q": q,
                               "n_train": len(tr), "n_calib": n}
    return pd.concat(preds, ignore_index=True), fitted


def block_bootstrap_diff(e_model: np.ndarray, e_ref: np.ndarray, block: int = 7, reps: int = 2000) -> tuple[float, float]:
    """95 % interval of MAE(model) - MAE(reference), resampling 7 day blocks."""
    d = np.abs(e_model) - np.abs(e_ref)
    n = len(d)
    rng = np.random.default_rng(SEED)
    starts = rng.integers(0, max(1, n - block + 1), size=(reps, int(np.ceil(n / block))))
    idx = (starts[:, :, None] + np.arange(block)).reshape(reps, -1)[:, :n]
    m = d[idx].mean(axis=1)
    return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def score(pred: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rows, skill, cover = [], [], []
    for (run, st, pol, lead), g in pred.groupby(["run", "station", "pollutant", "lead_day"]):
        g = g.dropna(subset=["obs", "persistence", "raw CAMS", "model"]).sort_values("target_day")
        if len(g) < 30:
            continue
        thr = THRESHOLD[pol]
        ob = g["obs"] >= thr
        mae = {}
        for method in ("persistence", "raw CAMS", "model"):
            e = g[method] - g["obs"]
            fo = g[method] >= thr
            h, mi, fa = int((fo & ob).sum()), int((~fo & ob).sum()), int((fo & ~ob).sum())
            mae[method] = e.abs().mean()
            rows.append({"run": run, "station": st, "pollutant": pol, "lead_day": lead, "method": method,
                         "days": len(g), "obs_mean": g["obs"].mean(), "bias": e.mean(), "mae": e.abs().mean(),
                         "rmse": float(np.sqrt((e ** 2).mean())), "r": g[method].corr(g["obs"]),
                         "threshold": thr, "event_days": int(ob.sum()),
                         "pod": h / (h + mi) if h + mi else np.nan,
                         "far": fa / (h + fa) if h + fa else np.nan,
                         "csi": h / (h + mi + fa) if h + mi + fa else np.nan})
        best = min(("persistence", "raw CAMS"), key=lambda k: mae[k])
        lo, hi = block_bootstrap_diff((g["model"] - g["obs"]).to_numpy(), (g[best] - g["obs"]).to_numpy())
        skill.append({"run": run, "station": st, "pollutant": pol, "lead_day": lead, "days": len(g),
                      "best_baseline": best, "mae_baseline": mae[best], "mae_model": mae["model"],
                      "skill_pct": 100 * (1 - mae["model"] / mae[best]),
                      "diff_ci_low": lo, "diff_ci_high": hi,
                      "beats_both": mae["model"] < mae["persistence"] and mae["model"] < mae["raw CAMS"],
                      "clearly_better": hi < 0})
        inside = (g["obs"] >= g["lower80"]) & (g["obs"] <= g["upper80"])
        cover.append({"run": run, "station": st, "pollutant": pol, "lead_day": lead, "days": len(g),
                      "coverage80": inside.mean(), "mean_width": (g["upper80"] - g["lower80"]).mean()})
    return pd.DataFrame(rows), pd.DataFrame(skill), pd.DataFrame(cover)


def main() -> None:
    obs = load_obs()
    obs_day, pers = observed(obs)
    t = build_table(obs_day, pers, cams_daily())
    pilot_district = t["station"].str.contains("Sultangazi|Ümraniye")
    pred_a, fitted = train_and_predict(t, pd.Series(True, index=t.index), "pooled")
    pred_b, _ = train_and_predict(t, ~pilot_district, "pilots held out")
    pred = pd.concat([pred_a, pred_b], ignore_index=True)
    pred = pred[pred["station"].isin(PILOTS)]
    sc, sk, cov = score(pred)
    OUT.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    pred.round(3).to_csv(OUT / "predictions.csv", index=False)
    sc.round(3).to_csv(OUT / "scores.csv", index=False)
    sk.round(3).to_csv(OUT / "skill_check.csv", index=False)
    cov.round(3).to_csv(OUT / "intervals.csv", index=False)
    for (pol, lead), f in fitted.items():
        joblib.dump({"features": FEATURES, **f}, MODELS / f"{pol}_day{lead}.joblib")
    n = t[between(t, TRAIN) & t["obs"].notna()].groupby("pollutant")["station"].nunique()
    print("training stations per pollutant:", n.to_dict())
    pd.set_option("display.width", 220)
    print(sk.round(2).to_string(index=False))
    print(cov.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
