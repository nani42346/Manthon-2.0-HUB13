"""Prepare small, fast files for the Streamlit app from the notebook outputs.

Run once after the notebook:   python Code/prepare_data.py
Reads  Outputs/            Writes  Dashboard/app_data/
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent.parent
SOURCE = HERE / "Outputs"
TARGET = HERE / "Dashboard" / "app_data"
TARGET.mkdir(exist_ok=True)

SENSORS = ["soil_moisture_pct", "air_temperature_c", "rainfall_mm", "canopy_index", "growth_day"]
HISTORY = ["sm_roll3", "sm_roll7", "ci_roll3", "ci_roll7", "sm_diff1", "ci_diff1"]
FEATURES = SENSORS + HISTORY

print("Reading the notebook results...")
data = pd.read_csv(SOURCE / "decision_view_all.csv.gz", low_memory=False, keep_default_na=True)
data["observed_dt"] = pd.to_datetime(data["observed_dt"])

# ---------------------------------------------------------------- 1. the chosen model
# Same steps as the notebook: learn medians, scaling and weights from the training plots only
has_label = data["stress_event_next_7d"].notna() & data["yield_loss_pct_next_7d"].notna()
train = data[(data["split"] == "train") & has_label]
test = data[(data["split"] == "test") & has_label]

median = train[FEATURES].median()
filled = train[FEATURES].fillna(median)
mean, std = filled.mean(), filled.std(ddof=0)


def scale(d):
    return ((d[FEATURES].fillna(median) - mean) / std).to_numpy()


stress_model = LogisticRegression(max_iter=500).fit(scale(train), train["stress_event_next_7d"])
loss_model = Ridge(alpha=1.0).fit(scale(train), train["yield_loss_pct_next_7d"])


def top_15_precision(d, risk):
    chosen = np.argsort(-risk, kind="stable")[: int(0.15 * len(d))]
    return float(d["stress_event_next_7d"].to_numpy()[chosen].mean())


risk_test = stress_model.predict_proba(scale(test))[:, 1]
precision = top_15_precision(test, risk_test)
auc = roc_auc_score(test["stress_event_next_7d"], risk_test)
expected = pd.read_csv(SOURCE / "final_test_comparison.csv").iloc[-1]
print(f"Model check: precision {precision:.4f} (notebook {expected['Precision']:.4f}), ROC-AUC {auc:.4f} (notebook {expected['ROC_AUC']:.4f})")
assert abs(precision - expected["Precision"]) < 0.002 and abs(auc - expected["ROC_AUC"]) < 0.002

# What happens when soil and canopy sensors are both offline?
offline = test.copy()
offline[["soil_moisture_pct", "canopy_index"] + HISTORY] = np.nan
risk_offline = stress_model.predict_proba(scale(offline))[:, 1]
offline_auc = roc_auc_score(test["stress_event_next_7d"], risk_offline)

# ---------------------------------------------------------------- 2. an honest loss range
# The notebook adds one fixed margin to every record. Most real losses are exactly 0, so for
# high-risk records that range is often wrong. Here the range is learned from validation
# records with a similar predicted loss.
val = data[(data["split"] == "validation") & has_label]
edges = np.quantile(val["expected_yield_loss_pct"], np.linspace(0, 1, 11))[1:-1]
group = np.digitize(val["expected_yield_loss_pct"], edges)
real = val["yield_loss_pct_next_7d"].to_numpy()
low = [float(np.quantile(real[group == g], 0.05)) for g in range(10)]
high = [float(np.quantile(real[group == g], 0.95)) for g in range(10)]

new_group = np.digitize(data["expected_yield_loss_pct"], edges)
data["new_low"], data["new_high"] = np.array(low)[new_group].round(1), np.array(high)[new_group].round(1)

seen = data[(data["split"] == "test") & has_label]
loss = seen["yield_loss_pct_next_7d"]
old_ok = loss.between(seen["loss_range_low"], seen["loss_range_high"])
new_ok = loss.between(seen["new_low"], seen["new_high"])
coverage = {"old_queue": float(old_ok[seen["selected"]].mean()), "new_queue": float(new_ok[seen["selected"]].mean()),
            "old_all": float(old_ok.mean()), "new_all": float(new_ok.mean())}
print("Loss range covers (unseen plots):", {k: round(v, 3) for k, v in coverage.items()})

# ---------------------------------------------------------------- 3. save
train_all = data[data["split"] == "train"]
settings = {
    "features": FEATURES, "sensors": SENSORS,
    "median": median.tolist(), "mean": mean.tolist(), "std": std.tolist(),
    "stress_weights": stress_model.coef_[0].tolist(), "stress_bias": float(stress_model.intercept_[0]),
    "loss_weights": np.ravel(loss_model.coef_).tolist(), "loss_bias": float(np.ravel(loss_model.intercept_)[0]),
    "cutoff": float(data.loc[data["selected"], "stress_risk"].min()),
    "low_soil": float(train_all["sm_roll3"].quantile(0.25)), "low_canopy": float(train_all["ci_roll3"].quantile(0.25)),
    "big_drop": float(train_all["sm_diff1"].quantile(0.10)),
    "range_edges": edges.tolist(), "range_low": low, "range_high": high,
    "coverage": coverage, "offline_auc": float(offline_auc),
}
(TARGET / "model.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")

# The real outcome is NOT saved: it is not known when the decision is made
keep = {
    "queue_rank": "rank", "selected": "selected", "record_id": "record_id", "plot_id": "plot_id", "farm": "farm", "crop": "crop",
    "observed_dt": "date", "soil_moisture_pct": "soil", "air_temperature_c": "temperature", "rainfall_mm": "rainfall",
    "canopy_index": "canopy", "growth_day": "growth_day", "stress_risk": "risk", "expected_yield_loss_pct": "loss",
    "new_low": "loss_low", "new_high": "loss_high", "expected_cost_saved": "cost_saved", "plot_group": "plot_group",
    "evidence_state": "evidence", "uncertain_because": "uncertain_because", "reason": "reason", "patch_status": "patch",
    "field_note": "note"}
records = data[list(keep)].rename(columns=keep).sort_values("rank").reset_index(drop=True)
for c in ["uncertain_because", "note"]:
    records[c] = records[c].fillna("")
for c in ["farm", "crop", "plot_group", "evidence", "uncertain_because", "patch", "note"]:
    records[c] = records[c].astype("category")
records.to_parquet(TARGET / "records.parquet", index=False)

outside = pd.read_csv(SOURCE / "records_outside_view.csv", dtype=str).fillna("")
outside.to_parquet(TARGET / "outside.parquet", index=False)
for f in sorted(TARGET.iterdir()):
    print(f"{f.name:18s} {f.stat().st_size / 1e6:6.1f} MB")
