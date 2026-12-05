import streamlit as st

import ui
from backend import config as C
from backend.predict import load_metrics
from ui import t

m = load_metrics()
ui.hero(t("home_title"), t("home_sub"))

c1, c2, _ = st.columns([1, 1, 2])
with c1:
    ui.stretch(st.page_link, "views/recommend.py", label=t("cta_recommend"), icon="🌾")
with c2:
    ui.stretch(st.page_link, "views/yield_pred.py", label=t("cta_yield"), icon="📈")

ui.stat_grid([
    (len(C.CROP_PROFILES), t("stat_crops"), "22 crops, 7 soil and weather inputs"),
    (len(C.STATES), t("stat_states"), f"{len(C.YIELD_CROPS)} crops x 3 seasons"),
    (f"{m['crop']['accuracy'] * 100:.1f}%" if m else "-", t("stat_acc"), "Random Forest classifier"),
    (f"{m['yield']['r2']:.2f}" if m else "-", t("stat_r2"), "Tuned Random Forest regressor"),
])

st.subheader("What you can do")
ui.card_grid([
    ("🌾", "Crop recommendation", "Top 3 crops with confidence, a field-fit score and a plain-language reason for each."),
    ("📈", "Yield prediction", "Tons per hectare with a likely range, total production, what-if sliders and crop comparison."),
    ("📊", "Data insights", "Interactive charts: correlations, yield trends, rainfall response, state and crop comparisons."),
    ("🎯", "Model performance", "Accuracy, R², RMSE, MAE, confusion matrix and a side-by-side model comparison."),
    ("📤", "Batch upload", "Upload a CSV, validate it, predict every row and download the results."),
    ("⛅", "Weather and tips", "Live forecast for your town plus crop, soil and season advice."),
    ("📄", "Reports and history", "PDF and CSV reports, plus a saved history of every prediction."),
    ("🌐", "Hindi and dark mode", "Switch language and theme from the sidebar. Works on phones and tablets."),
])

st.subheader("How it works")
left, right = st.columns([1, 1])
with left:
    st.html("""<ol class="ag-steps"><li><b>Enter your field data.</b> Soil nutrients, pH, temperature, humidity and rainfall, or pick a crop, state and season.</li>
<li><b>The models run.</b> A Random Forest classifier ranks crops; a Random Forest regressor estimates yield.</li>
<li><b>Read the result.</b> You get confidence, a likely range and the reasons behind each answer.</li>
<li><b>Act on it.</b> Follow the tips, download a PDF report, or compare other crops.</li></ol>""")
with right:
    st.info(C.SYNTH_NOTE, icon="ℹ️")
