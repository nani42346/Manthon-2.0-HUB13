import html

import numpy as np
import pandas as pd
import streamlit as st

from common import load_records, load_settings, page_title, plot_history, ring, score_readings, tag

settings = load_settings()
NAMES = {"soil": "soil_moisture_pct", "temperature": "air_temperature_c", "rainfall": "rainfall_mm", "canopy": "canopy_index", "growth_day": "growth_day"}
SENSORS = settings["sensors"]
page_title("Check a Plot", "Enter up to 7 daily readings, oldest first. The last row is today. Leave a cell empty if the reading is missing.")

samples = {
    "Dry plot with a weak canopy": ([22.0, 19.5, 17.0], [28, 30, 31], [1, 0, 0], [0.48, 0.44, 0.41], [40, 41, 42]),
    "Moist plot with a full canopy": ([38.0, 37.0, 39.5], [24, 25, 24], [8, 4, 9], [0.80, 0.81, 0.82], [40, 41, 42]),
    "Soil sensor missing today": ([24.0, 22.0, None], [27, 28, 29], [2, 0, 0], [0.55, 0.52, 0.50], [40, 41, 42]),
    "Soil and canopy sensors offline": ([None] * 3, [27, 28, 29], [2, 0, 0], [None] * 3, [40, 41, 42]),
}
c1, c2 = st.columns([1.3, 1])
start = c1.selectbox("Start from an example", list(samples))
plot_id = c2.text_input("Or load a real plot", placeholder="PL012189").strip().upper()

table = pd.DataFrame(dict(zip(["soil_moisture_pct", "air_temperature_c", "rainfall_mm", "canopy_index", "growth_day"], samples[start]))).astype(float)
if plot_id:
    past = plot_history(plot_id)
    if past.empty:
        st.warning(f"Plot {plot_id} was not found. The example is shown instead.")
        plot_id = ""
    else:
        table = past[list(NAMES)].rename(columns=NAMES).astype(float).reset_index(drop=True)
        st.caption(f"The last {len(table)} readings of {plot_id}, up to {past['date'].max():%d %b %Y}.")

left, right = st.columns([1.6, 1], gap="large")
with left:
    edited = st.data_editor(table[SENSORS], num_rows="dynamic", hide_index=True, width="stretch", key=f"readings_{start}_{plot_id}", column_config={
        "soil_moisture_pct": st.column_config.NumberColumn("Soil %", width="small", min_value=0, max_value=100),
        "air_temperature_c": st.column_config.NumberColumn("Air temp C", width="small", min_value=-20, max_value=65),
        "rainfall_mm": st.column_config.NumberColumn("Rain mm", width="small", min_value=0, max_value=500),
        "canopy_index": st.column_config.NumberColumn("Canopy index", width="small", min_value=0.0, max_value=1.0, format="%.2f"),
        "growth_day": st.column_config.NumberColumn("Growth day", width="small", min_value=0, max_value=365)})
    st.caption("Use the last row to add a day. The result changes as you type.")
    st.markdown("**What the model uses:** today's five readings, the averages of the last 3 and 7 readings, and the change since the last reading. "
                "It does not use crop type, field notes or canopy images, because they did not improve the queue.")

readings = edited.dropna(how="all").astype(float).reset_index(drop=True).tail(7)
with right, st.container(border=True):
    if readings.empty:
        st.info("Add at least one reading to see a result.")
        st.stop()
    result = score_readings(readings)
    if result["no_evidence"]:
        st.html(f'<div class="rec"><div><h3>No reliable result</h3><p>{tag("UNCERTAIN")}</p></div></div>')
        st.error("Soil moisture and canopy index are both missing. Without them the ranking is almost random "
                 f"(ROC-AUC {settings['offline_auc']:.2f}, where 0.50 is a coin toss), so no risk is shown.", icon=":material/block:")
        st.write("Repair one of the two sensors, or send someone to look at the plot.")
        st.stop()

    over = result["risk"] >= settings["cutoff"]
    state = "UNCERTAIN" if result["weak"] else "EVIDENCE COMPLETE"
    st.html(f"""<div class="rec">{ring(result["risk"], f"{100 * result['risk']:.0f}%", 104)}<div>
    <h3>{"High enough for the queue" if over else "Below the queue limit"}</h3><p>Stress risk in the next 7 days</p>{tag(state)}</div></div>
    <dl class="kv"><dt>Queue limit</dt><dd>{100 * settings["cutoff"]:.1f}% risk, from the current 15% queue</dd>
    <dt>Yield loss</dt><dd>{result["loss"]:.1f}% expected, range {result["low"]:.0f}% to {result["high"]:.0f}%</dd>
    <dt>Why</dt><dd>{html.escape("; ".join(result["why"]))}</dd></dl>""")
    if result["weak"]:
        st.warning("Weak evidence: " + "; ".join(result["weak"]) + ".", icon=":material/warning:")
    if not over:
        st.info("Below the limit does not mean safe.", icon=":material/info:")
    st.caption("Simulated data. This is not a crop diagnosis or treatment advice.")
