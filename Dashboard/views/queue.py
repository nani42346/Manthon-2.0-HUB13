import html

import altair as alt
import pandas as pd
import streamlit as st

from common import AMBER, GREEN, chart_style, load_outside, load_records, page_title, plot_history, ring, tag

SHOW_LIMIT = 1000
records = load_records()
page_title("Field Queue", "Plots ranked by seven-day stress risk. Select a row to see the evidence behind it.")

view = st.segmented_control("Records", ["Field queue", "Not selected", "Outside the decision view"], default="Field queue",
                            label_visibility="collapsed") or "Field queue"

# ---------------------------------------------------------------- records that were not scored
if view == "Outside the decision view":
    outside = load_outside()
    c1, c2 = st.columns([2, 1])
    reason = c1.selectbox("Reason", ["All reasons"] + sorted(outside["status"].unique()))
    find = c2.text_input("Find plot or record", placeholder="PL000001 or A0000006").strip().upper()
    d = outside if reason == "All reasons" else outside[outside["status"] == reason]
    if find:
        d = d[d["record_id"].str.contains(find, regex=False) | d["plot_id"].str.contains(find, regex=False)]
    st.write(f"**{len(d):,}** deliveries. They are not scored, and their original values are kept.")
    st.dataframe(d.head(SHOW_LIMIT), hide_index=True, width="stretch", column_config={
        "record_id": "Record", "plot_id": st.column_config.TextColumn("Plot", width=82), "farm_id": "Original farm", "observed_at": "Original time", "status": "Reason"})
    if len(d) > SHOW_LIMIT:
        st.caption(f"The table shows the first {SHOW_LIMIT:,} rows.")
    st.stop()

# ---------------------------------------------------------------- filters
c = st.columns([1, 1, 1.3, 1.3, 1.5, 1.5])
farm = c[0].selectbox("Farm", ["All"] + sorted(records["farm"].cat.categories))
crop = c[1].selectbox("Crop", ["All"] + sorted(records["crop"].cat.categories))
evidence = c[2].selectbox("Evidence", ["All", "UNCERTAIN", "EVIDENCE COMPLETE"], format_func=lambda x: x if x == "All" else x.capitalize())
group = c[3].selectbox("Plot group", ["All"] + sorted(records["plot_group"].cat.categories))
first_day, last_day = records["date"].min().date(), records["date"].max().date()
dates = c[4].date_input("Dates", (first_day, last_day), min_value=first_day, max_value=last_day)
find = c[5].text_input("Find plot or record", placeholder="PL012189").strip().upper()

mask = records["selected"] == (view == "Field queue")
for column, value in [("farm", farm), ("crop", crop), ("evidence", evidence), ("plot_group", group)]:
    if value != "All":
        mask &= records[column] == value
if len(dates) == 2:
    mask &= records["date"].between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))
if find:
    mask &= records["record_id"].str.contains(find, regex=False) | records["plot_id"].str.contains(find, regex=False)
d = records[mask]

if d.empty:
    st.info("No record matches these filters. Remove a filter, or look in another view.")
    st.stop()

top, button = st.columns([3, 1], vertical_alignment="center")
top.write(f"**{len(d):,}** records from **{d['plot_id'].nunique():,}** plots. **{100 * (d['evidence'] == 'UNCERTAIN').mean():.0f}%** are marked uncertain.")


def to_csv():
    return d.drop(columns=["note"]).to_csv(index=False).encode("utf-8")


button.download_button("Download these records", to_csv, "field_review_records.csv", "text/csv", icon=":material/download:", width="stretch")

# ---------------------------------------------------------------- table and detail
left, right = st.columns([1.75, 1], gap="medium")
with left:
    table = d.head(SHOW_LIMIT)[["rank", "plot_id", "farm", "crop", "date", "risk", "loss", "evidence"]].reset_index(drop=True)
    table["risk"] *= 100
    table["evidence"] = table["evidence"].astype(str).map({"UNCERTAIN": "Uncertain", "EVIDENCE COMPLETE": "Complete"})
    picked = st.dataframe(table, hide_index=True, width="stretch", height=640, on_select="rerun", selection_mode="single-row",
                          key=f"table_{view}_{farm}_{crop}_{evidence}_{group}_{dates}_{find}", column_config={
                              "rank": st.column_config.NumberColumn("Rank", format="localized", width=58),
                              "plot_id": st.column_config.TextColumn("Plot", width=82), "farm": st.column_config.TextColumn("Farm", width=48), "crop": st.column_config.TextColumn("Crop", width=74),
                              "date": st.column_config.DateColumn("Date", format="DD MMM YYYY", width=96),
                              "risk": st.column_config.ProgressColumn("Stress risk", format="%.1f%%", min_value=0, max_value=100, width=130),
                              "loss": st.column_config.NumberColumn("Yield loss", format="%.1f%%", width=76), "evidence": st.column_config.TextColumn("Evidence", width=90)})
    if len(d) > SHOW_LIMIT:
        st.caption(f"The table shows the first {SHOW_LIMIT:,} rows. The download has all of them.")

selected = picked.selection.rows
r = d.iloc[selected[0] if selected else 0]
with right, st.container(border=True):
    decision = f"Visit, rank {r['rank']:,}" if r["selected"] else f"Not selected, rank {r['rank']:,}"
    st.html(f"""<div class="rec">{ring(r["risk"], f"{100 * r['risk']:.0f}%", 92, color=GREEN)}<div><h3>{decision}</h3>
    <p>{html.escape(r["plot_id"])}, farm {r["farm"]}, {r["crop"]}</p>{tag(r["evidence"])}</div></div>""")
    if r["evidence"] == "UNCERTAIN":
        st.warning(f"Weak evidence: {r['uncertain_because']}. Check this before the visit.", icon=":material/warning:")
    if not r["selected"]:
        st.info("Not selected does not mean safe.", icon=":material/info:")
    saved = f"{r['cost_saved']:.1f} units, if the visit avoids the stress cost"
    st.html(f"""<dl class="kv"><dt>Why</dt><dd>{html.escape(r["reason"])}</dd>
    <dt>Stress risk</dt><dd>{100 * r["risk"]:.1f}% in the next 7 days</dd>
    <dt>Yield loss</dt><dd>{r["loss"]:.1f}% expected, range {r["loss_low"]:.0f}% to {r["loss_high"]:.0f}%</dd>
    <dt>Expected saving</dt><dd>{saved}</dd><dt>Plot group</dt><dd>{r["plot_group"]}</dd>
    <dt>Record and time</dt><dd>{html.escape(r["record_id"])}, {r["date"]:%d %b %Y}</dd>
    <dt>Field note</dt><dd>"{html.escape(str(r["note"]) or "empty")}" (shown only, never used)</dd></dl>""")

    past = plot_history(r["plot_id"], r["date"])
    if past["soil"].notna().sum() > 1:
        line = alt.Chart(past).encode(x=alt.X("date:T", title=None, axis=alt.Axis(format="%d %b", values=past["date"].tolist(), labelOverlap=True)),
                                      y=alt.Y("soil:Q", title="Soil moisture (%)", scale=alt.Scale(zero=True)),
                                      tooltip=[alt.Tooltip("date:T", format="%d %b %Y"), alt.Tooltip("soil:Q", title="Soil moisture %", format=".1f"),
                                               alt.Tooltip("canopy:Q", title="Canopy index", format=".2f")])
        st.altair_chart(chart_style(line.mark_line(color=GREEN, strokeWidth=2) + line.mark_point(color=GREEN, filled=True, size=70), 150), width="stretch")
    with st.expander("Last readings of this plot"):
        st.dataframe(past[["date", "soil", "canopy", "temperature", "rainfall", "growth_day"]], hide_index=True, width="stretch", column_config={
            "date": st.column_config.DateColumn("Date", format="DD MMM"), "soil": "Soil %", "canopy": "Canopy", "temperature": "Temp C",
            "rainfall": "Rain mm", "growth_day": "Growth day"})
