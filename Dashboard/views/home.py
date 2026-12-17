import html

import streamlit as st

from common import farm_summary, icon, load_records, load_result, ring, svg_image

records = load_records()
final = load_result("final_test_comparison.csv").iloc[-1]
executive = dict(load_result("executive_view.csv").values)
precision, recall = final["Precision"], final["Recall"]

# ---------------------------------------------------------------- hero
with st.container(key="hero"):
    st.html(f"""<div class="hero"><span class="pill">{icon("leaf", 16)} Seven-day crop stress risk</span>
    <h1>Know which plots<span>to visit first.</span></h1>
    <p>AgriReview ranks crop plots by stress risk, shows the evidence behind each choice, and keeps field visits within the 15% limit.</p></div>""")
    with st.container(horizontal=True):
        if st.button("Open field queue", type="primary", icon=":material/arrow_forward:", icon_position="right"):
            st.switch_page("views/queue.py")
        if st.button("Check a plot", icon=":material/eco:", icon_position="right"):
            st.switch_page("views/check_plot.py")
    st.html(f"""<div class="glass"><div>
    <div class="row"><span class="dot">{icon("list", 19)}</span><span>Visit limit used<b>{executive["Capacity used (% of eligible)"]}%</b></span></div>
    <div class="row"><span class="dot">{icon("shield", 19)}</span><span>Release status<b>Supervised pilot</b></span></div></div>
    <div class="g">{ring(precision, f"{100 * precision:.0f}%", 88, "rgba(255,255,255,.25)", "#a9cf7c", "#ffffff")}<br>of selected records had stress</div></div>""")

# ---------------------------------------------------------------- four cards
st.html(f"""<div class="center"><span class="up">{icon("leaf", 16)} WHAT YOU CAN DO</span>
<h2>From messy records to clear visits</h2><p>Four tools for farm managers and field teams.</p></div>""")
cards = [
    ("queue", "list", "Field Queue", "See the ranked visit list. Filter it by farm, crop or date, and open any record.", "views/queue.py"),
    ("check", "drop", "Check a Plot", "Enter recent soil, weather and canopy readings and get the stress risk.", "views/check_plot.py"),
    ("groups", "grid", "Plot Groups", "Compare healthy, moderate and dry plots, and see which plots fit no group.", "views/groups.py"),
    ("results", "chart", "Model Results", "See how 6 models compare, where the queue fails, and what we cannot claim.", "views/results.py"),
]
for col, (key, ico, title, text, target) in zip(st.columns(4), cards):
    with col, st.container(key=f"card_{key}"):
        st.html(f'<div class="ico">{icon(ico, 26)}</div><p class="cardt">{title}</p><p class="cardp">{text}</p>')
        st.page_link(target, label=f"Open {title}", icon=":material/arrow_forward:")

# ---------------------------------------------------------------- numbers
st.html(f"""<div class="band">
<div>{icon("box", 30, "#a9cf7c")}<b>{executive["Delivered objects"]}</b><span>Records delivered</span></div>
<div>{icon("check", 30, "#a9cf7c")}<b>{executive["Eligible observations"]}</b><span>Eligible observations</span></div>
<div>{icon("out", 30, "#a9cf7c")}<b>{executive["Objects outside the decision view"]}</b><span>Outside the decision view</span></div>
<div>{icon("eye", 30, "#a9cf7c")}<b>{executive["Observations selected for field review"]}</b><span>Selected for field review</span></div></div>""")

# ---------------------------------------------------------------- phone and farm overview
farms = farm_summary()
first = records.iloc[0]
left, middle, right = st.columns([1.15, 0.95, 1.7], gap="large")
with left:
    points = ["Every record shows its reasons", "Weak evidence is clearly marked", "Field notes are never followed as commands"]
    st.html('<div class="grow"><h2>Evidence that <em>travels</em> with every visit</h2>'
            '<p>Field teams see why a plot was chosen, what is missing, and how large the yield loss could be.</p><ul>'
            + "".join(f"<li><i>{icon('check', 14, '#ffffff')}</i>{p}</li>" for p in points) + "</ul></div>")
    if st.button("Read the report", type="primary", icon=":material/arrow_forward:", icon_position="right"):
        st.switch_page("views/report.py")

with middle:
    st.html(f"""<div class="phone"><h3>First visit</h3><small>Plot {html.escape(first.plot_id)}, farm {first.farm}, {first.crop}</small>
    <div class="pc"><span>Stress risk<b>{"High" if first.risk > 0.5 else "Medium"}</b></span>{ring(first.risk, f"{100 * first.risk:.0f}%", 56)}</div>
    <div class="pc"><span>Soil moisture<b>{first.soil:.1f}%</b></span>{ring(first.soil / 100, f"{first.soil:.0f}%", 56)}</div>
    <div class="pc"><span>Canopy index<b>{first.canopy:.2f}</b></span>{ring(first.canopy, f"{first.canopy:.2f}", 56)}</div>
    <div class="pc"><span>Expected yield loss<b>{first.loss:.1f}%</b><small>Range {first.loss_low:.0f}% to {first.loss_high:.0f}%</small></span></div></div>""")

with right:
    shapes = ["0,0 150,0 138,92 0,104", "156,0 318,0 306,84 144,92", "324,0 470,0 474,78 312,84", "476,0 620,0 620,70 480,78",
              "0,110 138,98 126,220 0,220", "144,98 306,90 300,220 132,220", "312,90 474,84 486,220 306,220", "480,84 620,76 620,220 492,220"]
    centers = [(70, 52), (230, 46), (395, 44), (548, 40), (64, 165), (218, 160), (394, 157), (555, 152)]
    lo, hi = farms["share"].min(), farms["share"].max()
    fields = ""
    for f, shape, (x, yy) in zip(farms.itertuples(), shapes, centers):
        t = (f.share - lo) / (hi - lo)
        dark, pale = (36, 80, 33), (196, 216, 172)
        rgb = tuple(int(p + (d - p) * t) for p, d in zip(pale, dark))
        ink = "#ffffff" if t > 0.5 else "#1d241b"
        fields += (f'<polygon points="{shape}" fill="rgb{rgb}"/><text x="{x}" y="{yy}" text-anchor="middle" font-size="15" font-weight="700" fill="{ink}">{f.farm}</text>'
                   f'<text x="{x}" y="{yy + 19}" text-anchor="middle" font-size="14" fill="{ink}">{100 * f.share:.1f}%</text>')
    rows = "".join(f"<tr><td>{r.rank}</td><td>{html.escape(r.plot_id)}</td><td>{r.farm}</td><td>{r.crop}</td><td>{100 * r.risk:.1f}%</td></tr>"
                   for r in records.head(4).itertuples())
    farm_map = svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 220" width="620" height="220" font-family="Arial,sans-serif">'
                         f'<rect width="620" height="220" fill="#f1f3e8"/>{fields}</svg>',
                         "Share of records selected: " + ", ".join(f"{f.farm} {100 * f.share:.1f}%" for f in farms.itertuples()))
    st.html(f"""<div class="panel"><h3>Farm overview</h3><small>Share of each farm's records selected for a visit. Drawing only, not a real map.</small>
    {farm_map}
    <table class="mini"><tr><th>Rank</th><th>Plot</th><th>Farm</th><th>Crop</th><th>Stress risk</th></tr>{rows}</table></div>""")

# ---------------------------------------------------------------- limits
st.html(f"""<div class="foot">
<div>{icon("eye", 28)}<span><b>Not selected does not mean safe</b>On unseen plots the queue finds {100 * recall:.0f}% of stress events and misses {100 - 100 * recall:.0f}%.</span></div>
<div>{icon("shield", 28)}<span><b>Simulated data</b>This is not a crop diagnosis and not treatment advice.</span></div>
<div>{icon("leaf", 28)}<span><b>People decide</b>A person reviews every selected record before a visit.</span></div></div>
<p class="credit">Field photo: U.S. Department of Agriculture, public domain.</p>""")
