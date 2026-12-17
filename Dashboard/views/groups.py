import streamlit as st

from common import bar_chart, farm_summary, load_records, load_result, page_title

page_title("Plot Groups", "Plots grouped by average soil moisture and canopy index. Outcomes are not used to place a plot in a group.")

groups = load_result("plot_groups.csv")
errors = load_result("error_investigation.csv").set_index("Plot_Group")
records = load_records()

for col, g in zip(st.columns(4), groups.itertuples()):
    with col, st.container(border=True):
        st.metric(g.plot_group, f"{g.Stress_percent:.1f}% stress", help="Share of records with stress in the next 7 days")
        st.write(f"{g.Plots:,} plots, {g.Observations:,} records")
        st.caption(groups.loc[g.Index, "What it means for the manager"])

none = groups[groups["plot_group"] == "No Stable Group"].iloc[0]
st.info(f"**{none['Observations']:,} observations ({100 * none['Observations'] / groups['Observations'].sum():.1f}%) fit no stable group.** "
        "Their odd and even readings point to different groups, or the plot has too few readings. Look at each record instead.", icon=":material/info:")

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Where the visits go")
    share = records.groupby("plot_group", observed=True)["selected"].mean().mul(100).reindex(groups["plot_group"]).rename("share").reset_index()
    share["plot_group"] = share["plot_group"].astype(str)
    st.altair_chart(bar_chart(share, "share", "plot_group", "Records selected for a visit (%)", ".1f"), width="stretch")
with right:
    st.subheader("Where stress is missed")
    missed = errors["Missed_%"].reindex(groups["plot_group"]).rename("missed").reset_index()
    missed.columns = ["plot_group", "missed"]
    st.altair_chart(bar_chart(missed, "missed", "plot_group", "Stress events not visited, unseen plots (%)", ".1f"), width="stretch")
healthy = errors.loc["Healthy"]
st.warning(f"In the Healthy group the queue missed **{healthy['Missed']:,.0f} of {healthy['Stress_Events']:,.0f}** stress events on unseen plots. "
           "These plots look safe to the sensors, so plan some routine checks there.", icon=":material/warning:")

st.subheader("Group details")
st.dataframe(groups, hide_index=True, width="stretch", column_config={
    "plot_group": "Group", "Plots": st.column_config.NumberColumn(format="localized"), "Observations": st.column_config.NumberColumn("Records", format="localized"),
    "Soil_moisture": st.column_config.NumberColumn("Soil moisture %", format="%.1f"), "Canopy_index": st.column_config.NumberColumn("Canopy index", format="%.2f"),
    "Stress_percent": st.column_config.NumberColumn("Stress %", format="%.1f"), "Yield_loss_percent": st.column_config.NumberColumn("Yield loss %", format="%.2f")})

st.subheader("By farm")
farms = farm_summary()
farms[["share", "risk"]] *= 100
st.dataframe(farms, hide_index=True, width="stretch", column_config={
    "farm": "Farm", "records": st.column_config.NumberColumn("Records", format="localized"), "selected": st.column_config.NumberColumn("Selected", format="localized"),
    "share": st.column_config.NumberColumn("Selected %", format="%.1f"), "risk": st.column_config.NumberColumn("Average risk %", format="%.1f"),
    "loss": st.column_config.NumberColumn("Average expected loss %", format="%.2f")})
