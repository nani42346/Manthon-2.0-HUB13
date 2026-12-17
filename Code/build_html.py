"""Build Dashboard/index.html, a single page that works without Python.

Run after prepare_data.py:   python Code/build_html.py
"""
import base64
import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path(__file__).resolve().parent
APP = SRC.parent / "Dashboard"
OUT = SRC.parent / "Outputs"
START = pd.Timestamp("2026-01-01")

r = pd.read_parquet(APP / "app_data" / "records.parquet").sort_values(["plot_id", "date", "record_id"]).reset_index(drop=True)
columns, parts = [], []


def add(name, values, kind, scale=1, missing=None):
    """Store one column as small whole numbers. The page divides by `scale` again."""
    v = pd.to_numeric(pd.Series(np.asarray(values))).astype(float) * scale
    limit = np.iinfo(kind).max
    assert v.dropna().between(0, limit - 1).all(), name
    if v.isna().any():
        assert missing is not None, name
    v = v.round().fillna(limit).astype(kind).to_numpy()
    parts.append(v)
    columns.append({"name": name, "type": {1: "Uint8Array", 2: "Uint16Array", 4: "Uint32Array"}[v.dtype.itemsize],
                    "scale": scale, "missing": int(limit) if missing else None})


def codes(name):
    c = r[name].astype("category")
    add(name, c.cat.codes, np.uint8)
    return [str(x) for x in c.cat.categories]


cats = {}
add("rank", r["rank"], np.uint32)
add("rec", r["record_id"].str[1:].astype(int), np.uint32)
add("plot", r["plot_id"].str[2:].astype(int), np.uint16)
add("risk", r["risk"], np.uint16, 10000)
add("loss", r["loss"], np.uint16, 100)
add("soil", r["soil"], np.uint16, 1000, True)
add("temp", r["temperature"], np.uint16, 1000, True)
add("rain", r["rainfall"], np.uint16, 1000, True)
add("canopy", r["canopy"], np.uint16, 10000, True)
# The reason text is stored as its three numbers
for name, pattern, kind, scale in [("why_soil", r"dry soil \(3-day avg ([\d.]+)%", np.uint16, 10), ("why_canopy", r"weak canopy \(3-day avg ([\d.]+)", np.uint16, 100),
                                   ("why_drop", r"soil moisture dropped ([\d.]+)", np.uint16, 10)]:
    add(name, r["reason"].str.extract(pattern)[0].astype(float), kind, scale, True)
add("day", (r["date"] - START).dt.days, np.uint8)
add("growth", r["growth_day"], np.uint8, 1, True)
for c in ["farm", "crop", "plot_group", "uncertain_because", "note"]:
    cats[c] = codes(c)

# Large numbers first, so every column starts at a valid position
order = sorted(range(len(parts)), key=lambda i: -parts[i].dtype.itemsize)
blob = gzip.compress(b"".join(parts[i].tobytes() for i in order), 9)
outside = pd.read_parquet(APP / "app_data" / "outside.parquet")
outside_blob = gzip.compress(json.dumps(outside[["record_id", "plot_id", "farm_id", "observed_at", "status"]].values.tolist()).encode(), 9)


def table(name):
    d = pd.read_csv(OUT / name)
    return json.loads(d.to_json(orient="records"))


payload = {
    "rows": len(r), "columns": [columns[i] for i in order], "cats": cats, "start": str(START.date()),
    "queue": int(r["selected"].sum()), "model": json.loads((APP / "app_data" / "model.json").read_text(encoding="utf-8")),
    "sponsor": (OUT / "sponsor_report.md").read_text(encoding="utf-8"), "context": (APP / "Business_Context.json").exists(),
    "t": {k: table(k + ".csv") for k in ["executive_view", "final_test_comparison", "model_choice", "evidence_comparison", "calibration", "test_uncertainty",
                                         "yield_loss_errors", "failure_tests", "pipeline_tests", "plot_groups", "error_investigation", "release_checks",
                                         "outside_view_reasons", "missing_evidence"]}}
page = (SRC / "template.html").read_text(encoding="utf-8")
b64 = lambda b: base64.b64encode(b).decode()
for key, value in {"__DATA__": json.dumps(payload, allow_nan=False).replace("<", "\\u003c"), "__RECORDS__": b64(blob), "__OUTSIDE__": b64(outside_blob),
                   "__PHOTO__": b64((APP / "assets" / "field.jpg").read_bytes()), "__ICON__": b64((APP / "assets" / "icon.svg").read_bytes())}.items():
    assert key in page, key
    page = page.replace(key, value)
(APP / "index.html").write_text(page, encoding="utf-8")
print(f"Saved index.html, {(APP / 'index.html').stat().st_size / 1e6:.1f} MB, {len(r):,} records")
