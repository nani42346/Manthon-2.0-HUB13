"""AgriReview - crop stress field review app (UC04).   Run:  streamlit run app.py"""
import streamlit as st

from common import DATA, HERE, add_styles

st.set_page_config(page_title="AgriReview - Crop Stress Field Review", page_icon=str(HERE / "assets" / "icon.svg"),
                   layout="wide", initial_sidebar_state="collapsed")

if not (DATA / "records.parquet").exists():
    st.error("The app data is missing. Run `python Code/prepare_data.py` first, then refresh this page.")
    st.stop()

add_styles()
st.logo(str(HERE / "assets" / "logo.svg"), size="large")

page = st.navigation([
    st.Page("views/home.py", title="Home", default=True),
    st.Page("views/queue.py", title="Field Queue", url_path="queue"),
    st.Page("views/check_plot.py", title="Check a Plot", url_path="check-plot"),
    st.Page("views/groups.py", title="Plot Groups", url_path="groups"),
    st.Page("views/results.py", title="Model Results", url_path="results"),
    st.Page("views/report.py", title="Report", url_path="report"),
], position="top")
page.run()
