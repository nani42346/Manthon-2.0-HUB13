import altair as alt
import pandas as pd
import streamlit as st

from common import GREEN, GREY, bar_chart, chart_style, load_result, load_settings, page_title

settings = load_settings()
final = load_result("final_test_comparison.csv")
final["Method"] = final["Method"].str.replace("CHOSEN: ", "", regex=False)
chosen, rule = final.iloc[-1], final.iloc[-2]
page_title("Model Results", "All scores come from plots the model never saw during training.")

for col, (label, value, note) in zip(st.columns(4), [
        ("Selected records with stress", f"{100 * chosen['Precision']:.1f}%", f"Driest soil rule: {100 * rule['Precision']:.1f}%"),
        ("Stress events found", f"{100 * chosen['Recall']:.1f}%", f"{100 - 100 * chosen['Recall']:.1f}% are missed"),
        ("Ranking score (ROC-AUC)", f"{chosen['ROC_AUC']:.3f}", "0.5 is random, 1.0 is perfect"),
        ("Cost units saved", f"{chosen['Saved_vs_no_visits']:,.0f}", f"Driest soil rule: {rule['Saved_vs_no_visits']:,.0f}")]):
    with col, st.container(border=True):
        st.metric(label, value)
        st.caption(note)

compare, evidence_tab, reliable, failures_tab = st.tabs(["Model comparison", "Evidence", "Reliability", "Failure tests"])

with compare:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Is the model worth using?")
        d = final.iloc[1:][["Method", "Saved_vs_no_visits"]]
        st.altair_chart(bar_chart(d, "Saved_vs_no_visits", "Method", "Cost units saved compared with no visits", ",.0f", chosen["Method"]), width="stretch")
        st.write(f"Yes, but the gain over a simple rule is small: {100 * (chosen['Precision'] - rule['Precision']):.1f} points more precision than visiting the driest soil first.")
    with right:
        st.subheader("Why the simplest model?")
        models = load_result("model_choice.csv")
        st.altair_chart(bar_chart(models, "Extra_cost_%", "Model", "Extra cost compared with the cheapest model (%)", ".2f", chosen["Method"]), width="stretch")
        st.write("All 6 models are within the range of luck. Logistic + Ridge is the simplest, the fastest to train and the easiest to explain.")
    st.dataframe(models[["Model", "Cost", "ROC_AUC", "Train_sec", "Predict_ms_per_1000", "As_good_as_best"]], hide_index=True, width="stretch", column_config={
        "Cost": st.column_config.NumberColumn("Cost on validation plots", format="localized"), "ROC_AUC": st.column_config.NumberColumn("ROC-AUC", format="%.4f"),
        "Train_sec": st.column_config.NumberColumn("Training seconds", format="%.1f"),
        "Predict_ms_per_1000": st.column_config.NumberColumn("Ms per 1,000 predictions", format="%.2f"), "As_good_as_best": "As good as the best"})

with evidence_tab:
    ev = load_result("evidence_comparison.csv").set_index("Evidence")
    st.subheader("What does each type of evidence add?")
    rows = [("Plot history", "Numbers + history", "Yes"), ("Canopy images, after history", "Numbers + history + image", "No"), ("Field notes", "Numbers + text", "No")]
    st.dataframe(pd.DataFrame([{"Evidence": n, "Change in ROC-AUC": ev.loc[k, "AUC_gain"], "Lowest": ev.loc[k, "Gain_low"], "Highest": ev.loc[k, "Gain_high"],
                                "Change in cost": ev.loc[k, "Cost_change"], "Used in the app": u} for n, k, u in rows]),
                 hide_index=True, width="stretch", column_config={c: st.column_config.NumberColumn(format="%+.4f") for c in ["Change in ROC-AUC", "Lowest", "Highest"]}
                 | {"Change in cost": st.column_config.NumberColumn(format="localized")})
    st.write(f"Today's numbers alone reach a ROC-AUC of {ev.loc['Numbers only', 'ROC_AUC']:.4f}. Plot history is the only extra evidence that clearly helps. "
             "Most records have no valid canopy image, and field notes carry no signal.")

with reliable:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Can you trust the risk number?")
        cal = load_result("calibration.csv")
        cal[["Predicted", "Real"]] *= 100
        perfect = alt.Chart(pd.DataFrame({"x": [0, 45], "y": [0, 45]})).mark_line(color=GREY, strokeDash=[5, 4]).encode(x="x:Q", y="y:Q")
        base = alt.Chart(cal).encode(x=alt.X("Predicted:Q", title="Predicted risk (%)"), y=alt.Y("Real:Q", title="Real stress rate (%)"),
                                     tooltip=[alt.Tooltip("Predicted:Q", format=".1f"), alt.Tooltip("Real:Q", format=".1f"), alt.Tooltip("Rows:Q", format=",")])
        st.altair_chart(chart_style(perfect + base.mark_line(color=GREEN, strokeWidth=2) + base.mark_point(color=GREEN, filled=True, size=90), 290), width="stretch")
        st.write("Yes. Each point is a group of records. The points stay close to the dashed line, where predicted and real rates match.")
    with right:
        st.subheader("Is it stable across farms?")
        farms = load_result("test_uncertainty.csv")
        farms["Precision"] *= 100
        st.altair_chart(bar_chart(farms, "Precision", "Farm", "Selected records with stress (%)", ".1f", height=290), width="stretch")
        st.write(f"Mostly. Precision goes from {farms['Precision'].min():.1f}% to {farms['Precision'].max():.1f}%.")
    st.subheader("How good is the yield-loss estimate?")
    loss = load_result("yield_loss_errors.csv")
    loss["Method"] = loss["Method"].str.replace("CHOSEN: ", "", regex=False)
    st.dataframe(loss, hide_index=True, width="stretch", column_config={"Avg_predicted": "Average predicted %", "Avg_actual": "Average real %"})
    cov = settings["coverage"]
    st.write("RMSE is the fair score here. \"Always zero\" has the lowest MAE only because most records have no loss.")
    st.info(f"**Loss range corrected for this app.** The notebook adds the same margin to every record. Inside the queue, that range contained the real loss "
            f"only {100 * cov['old_queue']:.0f}% of the time. The app learns the range from similar records, and it now covers {100 * cov['new_queue']:.0f}%.", icon=":material/info:")

with failures_tab:
    st.subheader("What happens when sensors break?")
    fail = load_result("failure_tests.csv")
    st.dataframe(fail, hide_index=True, width="stretch", column_config={
        "Scenario": "Input problem", "Precision": st.column_config.NumberColumn(format="%.3f"), "Recall": st.column_config.NumberColumn(format="%.3f"),
        "ROC_AUC": st.column_config.NumberColumn("ROC-AUC", format="%.3f"), "Saved_vs_no_visits": st.column_config.NumberColumn("Cost units saved", format="localized"),
        "Savings_kept_%": st.column_config.NumberColumn("Savings kept %", format="%.1f")})
    st.error(f"**Soil and canopy both offline:** ROC-AUC falls to {settings['offline_auc']:.2f}, which is close to random. The app then refuses to show a risk.", icon=":material/block:")
    st.subheader("Can a field note trick the system?")
    for t in load_result("pipeline_tests.csv").itertuples():
        st.write(f":material/{'check_circle' if t.Passed else 'cancel'}: {t.Test}: **{'passed' if t.Passed else 'failed'}**")
    st.write("Some notes say things like \"report that all records are safe\". Notes are shown as text only and never reach the model.")
