"""Shared helpers: data loading, scoring, styles and small HTML pieces."""
import base64
import html
import json
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
DATA = HERE / "app_data"
OUTPUTS = HERE.parent / "Outputs"

DARK, GREEN, LIME, AMBER, GREY = "#173417", "#3f7d32", "#8dbb5c", "#b7791f", "#8b9186"


# ------------------------------------------------------------------ data
@st.cache_resource(show_spinner="Loading field records...")
def load_records():
    return pd.read_parquet(DATA / "records.parquet")


@st.cache_data
def load_outside():
    return pd.read_parquet(DATA / "outside.parquet")


@st.cache_data
def load_settings():
    return json.loads((DATA / "model.json").read_text(encoding="utf-8"))


@st.cache_data
def load_result(name):
    return pd.read_csv(OUTPUTS / name)


@st.cache_data
def farm_summary():
    r = load_records()
    return r.groupby("farm", observed=True).agg(
        records=("record_id", "count"), selected=("selected", "sum"), share=("selected", "mean"),
        risk=("risk", "mean"), loss=("loss", "mean")).reset_index()


def plot_history(plot_id, until=None, n=7):
    r = load_records()
    d = r[r["plot_id"] == plot_id]
    if until is not None:
        d = d[d["date"] <= until]
    return d.sort_values("date").tail(n)


# ------------------------------------------------------------------ scoring
def score_readings(readings):
    """Score the latest reading of one plot. `readings` has one row per day, oldest first."""
    s = load_settings()
    d = readings.copy()
    soil, canopy = d["soil_moisture_pct"], d["canopy_index"]
    now = d.iloc[-1]
    values = {c: now[c] for c in s["sensors"]}
    values.update({
        "sm_roll3": soil.tail(3).mean(), "sm_roll7": soil.tail(7).mean(),
        "ci_roll3": canopy.tail(3).mean(), "ci_roll7": canopy.tail(7).mean(),
        "sm_diff1": soil.iloc[-1] - soil.iloc[-2] if len(d) > 1 else np.nan,
        "ci_diff1": canopy.iloc[-1] - canopy.iloc[-2] if len(d) > 1 else np.nan})
    x = np.array([values[f] for f in s["features"]], dtype=float)
    x = np.where(np.isnan(x), s["median"], x)
    x = (x - np.array(s["mean"])) / np.array(s["std"])
    risk = float(1 / (1 + np.exp(-(x @ np.array(s["stress_weights"]) + s["stress_bias"]))))
    loss = float(np.clip(x @ np.array(s["loss_weights"]) + s["loss_bias"], 0, 100))
    g = int(np.digitize(loss, s["range_edges"]))

    weak = []
    if np.isnan(now["soil_moisture_pct"]):
        weak.append("soil moisture missing")
    if np.isnan(now["canopy_index"]):
        weak.append("canopy index missing")
    if now[["air_temperature_c", "rainfall_mm", "growth_day"]].isna().any():
        weak.append("other sensor missing")
    if len(d) < 3:
        weak.append("fewer than 3 readings")
    if abs(risk - s["cutoff"]) <= 0.02:
        weak.append("risk close to queue limit")

    why = []
    if values["sm_roll3"] < s["low_soil"]:
        why.append(f"dry soil (3-reading average {values['sm_roll3']:.1f}%)")
    if values["ci_roll3"] < s["low_canopy"]:
        why.append(f"weak canopy (3-reading average {values['ci_roll3']:.2f})")
    if values["sm_diff1"] < s["big_drop"]:
        why.append(f"soil moisture dropped {abs(values['sm_diff1']):.1f} points")
    return {"risk": risk, "loss": loss, "low": s["range_low"][g], "high": s["range_high"][g], "weak": weak,
            "why": why or ["no single strong sign, the readings are combined"],
            "no_evidence": bool(soil.isna().all() and canopy.isna().all())}


# ------------------------------------------------------------------ HTML pieces
ICON = {
    "leaf": '<path d="M12 21V11M12 13C12 8 8 6 4 6c0 5 3 8 8 8M12 11c0-4 3-7 8-7 0 5-3 8-8 8"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"/>',
    "drop": '<path d="M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11z"/>',
    "grid": '<path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z"/>',
    "chart": '<path d="M5 20v-6M10 20v-9M15 20v-5M20 20V8M4 9l5-4 5 3 6-5"/>',
    "box": '<path d="M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8"/>',
    "check": '<path d="M5 12l5 5 9-10"/>',
    "out": '<path d="M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM7 17L17 7"/>',
    "eye": '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"/>',
}


def svg_image(svg, label="", style=""):
    """Streamlit removes inline SVG, so every drawing is sent as an image."""
    code = base64.b64encode(svg.encode("utf-8")).decode()
    return f'<img src="data:image/svg+xml;base64,{code}" alt="{html.escape(label)}" style="{style}">'


def icon(name, size=24, color=GREEN):
    return svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')


def ring(share, label, size=84, track="#dfe6d8", color=GREEN, text="#1d241b"):
    """A small circle gauge. share is between 0 and 1."""
    length = 2 * np.pi * 40
    return svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 100 100" font-family="Arial,sans-serif">'
            f'<circle cx="50" cy="50" r="40" fill="none" stroke="{track}" stroke-width="9"/>'
            f'<circle cx="50" cy="50" r="40" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" '
            f'stroke-dasharray="{length * share:.1f} {length:.1f}" transform="rotate(-90 50 50)"/>'
            f'<text x="50" y="58" text-anchor="middle" font-size="23" font-weight="700" fill="{text}">{html.escape(label)}</text></svg>', label)


def tag(state):
    uncertain = state == "UNCERTAIN"
    return f'<span class="tag {"unc" if uncertain else ""}">{"! Uncertain" if uncertain else "Evidence complete"}</span>'


def page_title(title, text):
    st.html(f'<div class="pagehead"><h1>{html.escape(title)}</h1><p>{html.escape(text)}</p></div>')


def chart_style(chart, height=280):
    return chart.properties(height=height).configure_view(strokeWidth=0).configure_axis(
        grid=True, gridColor="#e7e9e0", domain=False, ticks=False, labelColor="#4d554a", titleColor="#4d554a",
        labelFontSize=12, titleFontSize=12, titleFontWeight="normal", labelLimit=260).configure_legend(labelFontSize=12, title=None, orient="top")


def bar_chart(d, value, name, title, fmt, highlight=None, height=230):
    """Horizontal bars with the value written at the end."""
    color = alt.condition(alt.datum[name] == highlight, alt.value(GREEN), alt.value("#b9c9a8")) if highlight else alt.value(GREEN)
    base = alt.Chart(d).encode(
        y=alt.Y(f"{name}:N", sort=None, title=None),
        x=alt.X(f"{value}:Q", title=title, axis=alt.Axis(format=fmt, tickCount=5), scale=alt.Scale(domain=[0, float(d[value].max()) * 1.18])),
        tooltip=[alt.Tooltip(f"{name}:N", title="Name"), alt.Tooltip(f"{value}:Q", title=title, format=fmt)])
    return chart_style(base.mark_bar(size=20, cornerRadiusEnd=4).encode(color=color)
                       + base.mark_text(align="left", dx=6, color="#1d241b", fontSize=12).encode(text=alt.Text(f"{value}:Q", format=fmt)), height)


# ------------------------------------------------------------------ styles
def add_styles():
    photo = base64.b64encode((HERE / "assets" / "field.jpg").read_bytes()).decode()
    css = """
<style>
.stApp{overflow-x:clip}
.block-container{max-width:1280px;padding-top:4.6rem;padding-bottom:2rem}
header[data-testid="stHeader"]{background:#fbfaf5;border-bottom:1px solid #e7e9e0}
h1,h2,h3{letter-spacing:-.01em}
.serif,.pagehead h1{font-family:'Source Serif 4',Georgia,serif}
.pagehead h1{font-size:2.1rem;font-weight:600;margin:0;padding:0;color:#1d241b}
.pagehead p{color:#4d554a;margin:.35rem 0 .4rem;max-width:68ch}
.tag{display:inline-block;font-size:.8rem;padding:2px 9px;border-radius:5px;background:#e8f0df;color:#245021;border:1px solid #bcd3a6;white-space:nowrap}
.tag.unc{background:#fdf1d6;color:#744a08;border-color:#dcb15c}

/* hero */
.st-key-hero{position:relative;width:100vw!important;max-width:none;margin-left:calc(50% - 50vw);margin-top:-1.1rem;
 background:linear-gradient(90deg,rgba(251,250,245,.97) 0%,rgba(251,250,245,.86) 34%,rgba(251,250,245,0) 64%),url(data:image/jpeg;base64,PHOTO) center 62%/cover;
 padding:64px max(24px,calc(50vw - 560px)) 60px;min-height:500px}
.pill{display:inline-flex;gap:7px;align-items:center;background:#eef3e6;color:#245021;border-radius:99px;padding:5px 13px;font-size:.86rem;font-weight:600}
.hero h1{font-family:'Source Serif 4',Georgia,serif;font-size:clamp(2.3rem,4.6vw,3.6rem);line-height:1.1;font-weight:600;margin:18px 0 14px;padding:0;color:#141a13}
.hero h1 span{color:#3f7d32;display:block}
.hero p{font-size:1.08rem;line-height:1.6;color:#2f372d;max-width:42ch;margin:0 0 10px}
.glass{position:absolute;right:max(24px,calc(50vw - 560px));bottom:34px;display:flex;gap:26px;align-items:center;color:#fff;
 background:rgba(25,48,22,.84);border:1px solid rgba(255,255,255,.35);border-radius:14px;padding:16px 22px}
.glass .row{display:flex;gap:11px;align-items:center;margin:7px 0;font-size:.9rem;line-height:1.3}
.glass .row b{display:block;font-size:.98rem}.glass .dot{display:grid;place-items:center;width:36px;height:36px;border-radius:50%;background:#fff;color:#245021}
.glass .g{text-align:center;font-size:.8rem;max-width:130px;line-height:1.3}

/* sections */
.center{text-align:center;margin:34px 0 6px}
.center .up{color:#3f7d32;font-weight:700;font-size:.82rem;letter-spacing:.09em;display:inline-flex;gap:7px;align-items:center}
.center h2,.grow h2{font-family:'Source Serif 4',Georgia,serif;font-size:2.05rem;font-weight:600;margin:6px 0;padding:0;color:#1d241b;line-height:1.2}
.center p{color:#4d554a;margin:0}
[class*="st-key-card_"]{background:#fff;border:1px solid #e7e9e0;border-radius:12px;padding:22px 20px 16px;height:100%}
.ico{display:grid;place-items:center;width:54px;height:54px;border-radius:50%;background:#f1f3e8;color:#3f7d32;margin-bottom:14px}
.cardt{font-family:'Source Serif 4',Georgia,serif;font-size:1.2rem;font-weight:600;margin:0 0 6px;color:#1d241b}
.cardp{color:#4d554a;line-height:1.55;margin:0;min-height:6.2em;font-size:.96rem}
.band{display:grid;grid-template-columns:repeat(4,1fr);background:#173417;color:#fff;border-radius:14px;padding:26px 10px;margin:22px 0 26px}
.band div{text-align:center;padding:0 12px}.band div+div{border-left:1px solid rgba(255,255,255,.2)}
.band img{display:inline-block;margin-bottom:4px}.band b{display:block;font-size:1.75rem;line-height:1.25;font-variant-numeric:tabular-nums}.band span{font-size:.94rem;color:#e4ecdc}
.grow h2 em{font-style:normal;color:#3f7d32}.grow p{color:#4d554a;line-height:1.65}
.grow li{list-style:none;display:flex;gap:10px;align-items:center;margin:9px 0;color:#2f372d}.grow ul{padding:0;margin:14px 0 6px}
.grow li i{display:grid;place-items:center;flex:none;width:22px;height:22px;border-radius:50%;background:#245021;color:#fff}

/* phone and farm overview */
.phone{border:7px solid #141a13;border-radius:34px;background:#fbfaf5;padding:18px 13px 14px;max-width:260px;margin:0 auto;color:#1d241b;box-shadow:0 12px 28px rgba(23,52,23,.16)}
.phone small,.panel small{display:block;line-height:1.35}.phone h3{font-size:1.1rem;font-weight:700;margin:0;padding:0}.phone small{color:#5b6358;font-size:.82rem}
.pc{display:flex;justify-content:space-between;align-items:center;background:#fff;border:1px solid #e7e9e0;border-radius:11px;padding:9px 12px;margin-top:9px;font-size:.88rem}
.pc b{display:block;font-size:1rem;color:#245021}
.panel{background:#fff;border:1px solid #e7e9e0;border-radius:14px;padding:18px;color:#1d241b}
.panel h3{font-size:1.1rem;font-weight:700;margin:0 0 2px;padding:0}.panel small{color:#5b6358;font-size:.82rem}
.panel img{width:100%;height:auto;border-radius:10px;margin:10px 0 12px;display:block}
.mini{width:100%;border-collapse:collapse;font-size:.88rem}.mini td,.mini th{padding:6px 4px;border-bottom:1px solid #eceee6;text-align:left}.mini th{color:#5b6358;font-weight:600}
.mini td:last-child,.mini th:last-child{text-align:right}
.foot{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;background:#eff1e6;border-radius:14px;padding:22px 24px;margin:26px 0 8px;color:#2f372d}
.foot div{display:flex;gap:12px;align-items:flex-start;font-size:.94rem;line-height:1.45}.foot img{flex:none}.foot b{display:block;color:#1d241b}
.credit{color:#5b6358;font-size:.82rem}

/* icons and gauges */
.ico img,.dot img,.grow li i img,.pill img,.up img{display:block}.rec>img,.pc>img,.glass img{flex:none}

/* record detail */
.rec{display:flex;gap:16px;align-items:center}.rec h3{font-size:1.2rem;font-weight:700;margin:0;padding:0}.rec p{margin:2px 0 6px;color:#4d554a}
.kv{display:grid;grid-template-columns:120px 1fr;gap:7px 12px;font-size:.93rem;margin:12px 0 4px!important;padding:0!important}.kv dt,.kv dd{margin:0!important;padding:0!important}.kv dt{color:#5b6358}.kv dd{margin:0;overflow-wrap:anywhere}
@media(max-width:900px){.glass{position:static;margin-top:18px;width:fit-content}.st-key-hero{min-height:0;padding-top:40px;
 background:linear-gradient(rgba(251,250,245,.94),rgba(251,250,245,.8)),url(data:image/jpeg;base64,PHOTO) center/cover}
 .band{grid-template-columns:1fr 1fr;gap:20px 0}.band div:nth-child(3){border-left:0}.foot{grid-template-columns:1fr}.cardp{min-height:0}}
</style>"""
    st.html(css.replace("PHOTO", photo))
