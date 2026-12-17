import streamlit as st

from common import HERE, OUTPUTS, load_result, load_settings, page_title

page_title("Report", "The decision, the checks behind it, and what this product cannot claim.")
settings = load_settings()
checks = load_result("release_checks.csv")
final = load_result("final_test_comparison.csv").iloc[-1]

st.success("**Decision: release only as a supervised pilot.** Use the queue to decide where to look first. "
           "A person reviews every selected record. Automatic actions and treatment advice are not allowed.", icon=":material/verified_user:")

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Release checks")
    for c in checks.itertuples():
        st.write(f":material/{'check_circle' if c.Passed else 'cancel'}: {c.Check}: **{c.Result}**")
    st.subheader("Executive view")
    st.dataframe(load_result("executive_view.csv"), hide_index=True, width="stretch")
with right:
    st.subheader("Why records are outside the view")
    st.dataframe(load_result("outside_view_reasons.csv"), hide_index=True, width="stretch", column_config={"Deliveries": st.column_config.NumberColumn(format="localized")})
    st.subheader("Missing and repaired evidence")
    st.dataframe(load_result("missing_evidence.csv"), hide_index=True, width="stretch", height=250,
                 column_config={"Eligible rows": st.column_config.NumberColumn(format="localized"), "Percent": st.column_config.NumberColumn(format="%.2f%%")})

st.subheader("Limitations")
st.markdown(f"""
1. All records, canopy patches and outcomes are simulated. This is not a validated crop diagnosis.
2. The queue misses {100 - 100 * final['Recall']:.0f}% of stress events on unseen plots. **Not selected does not mean safe.**
3. If soil and canopy sensors are both offline, the ranking is close to random (ROC-AUC {settings['offline_auc']:.2f}) and must not be used.
4. If a sensor reads wrong values that look normal, the app cannot detect it. Sensors need regular checks.
5. The saving assumes that every visit to a stressed plot avoids the full 60 units. The data has no record of visits, so this is not proven.
6. Dry soil and weak canopy are linked with stress. This does not prove that watering, or any other action, prevents it.
7. The test uses new plots from the same period, not a new season.
8. Canopy patches are tiny 8x8 synthetic arrays, not photographs.
{'' if (HERE / 'Business_Context.json').exists() else '9. Business_Context.json was not supplied. Limits and costs come from the problem statement.'}
""")

st.subheader("Downloads")
with st.container(horizontal=True):
    for name, label in [("sponsor_report.md", "Sponsor report"), ("field_review_queue.csv", "Full field queue"), ("records_outside_view.csv", "Records outside the view")]:
        path = OUTPUTS / name
        if path.exists():
            st.download_button(label, path.read_bytes, name, icon=":material/download:")
st.caption("The full field queue file comes from the notebook, so it still has the notebook's original loss range. Use the download on the Field Queue page for the corrected range.")
