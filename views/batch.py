import pandas as pd
import plotly.express as px
import streamlit as st

import ui
from backend import config as C
from backend import db
from backend.predict import batch_recommend, batch_yield, detect_mode
from ui import t

ui.page_header(t("batch_title"), "Upload a CSV with many fields. We validate it, predict every row and let you download the results.", "📤")

MAX_ROWS = 20000
crop_tpl = pd.DataFrame([[90, 42, 43, 21, 82, 6.5, 203], [20, 130, 200, 22.6, 92, 5.9, 113]], columns=C.CROP_FEATURES)
yield_tpl = pd.DataFrame([["Wheat", "Punjab", "Rabi", 400, 19, 120, 2, 7, 5], ["Rice", "West Bengal", "Kharif", 1200, 26, 100, 2, 6, 3]],
                         columns=C.YIELD_FEATURES + ["area_ha"])

with st.expander("Need a template? Download an example file", expanded=False):
    a, b = st.columns(2)
    with a:
        ui.stretch(st.download_button, "Crop recommendation template", crop_tpl.to_csv(index=False), "template_crop_recommendation.csv", "text/csv", key="tpl_crop")
        st.caption("Columns: " + ", ".join(C.CROP_FEATURES))
    with b:
        ui.stretch(st.download_button, "Yield prediction template", yield_tpl.to_csv(index=False), "template_yield.csv", "text/csv", key="tpl_yield")
        st.caption("Columns: " + ", ".join(C.YIELD_FEATURES) + " (optional: area_ha)")

up = st.file_uploader("Upload your CSV file", type=["csv"], key="batch_upload")
use_sample = st.toggle("Or try with 25 sample rows from the bundled data", key="batch_sample")

df = None
if up is not None:
    try:
        df = pd.read_csv(up)
    except Exception as ex:
        st.error(f"Could not read this file as CSV: {ex}")
elif use_sample:
    df = pd.read_csv(C.CROP_CSV).drop(columns=[C.CROP_TARGET]).sample(25, random_state=3)

if df is None:
    st.info("Upload a CSV file to begin. Column names must match the template.", icon="📄")
    st.stop()
if df.empty:
    st.error("The file has no rows.")
    st.stop()
if len(df) > MAX_ROWS:
    st.warning(f"Only the first {MAX_ROWS:,} rows will be used.")
    df = df.head(MAX_ROWS)

df.columns = [str(c).strip() for c in df.columns]
mode = detect_mode(df)
st.markdown(f"**Preview** ({len(df):,} rows, {len(df.columns)} columns)")
ui.table(df.head(10))

if mode is None:
    st.error("Columns not recognised. Include either " + ", ".join(C.CROP_FEATURES) + " (crop recommendation) or "
             + ", ".join(C.YIELD_FEATURES) + " (yield prediction).")
    st.stop()
st.success("Detected: " + ("crop recommendation" if mode == "recommend" else "yield prediction") + " file.")

if ui.stretch(st.button, "Run predictions", type="primary", key="batch_run"):
    with st.spinner("Predicting..."):
        out = batch_recommend(df) if mode == "recommend" else batch_yield(df)
    st.session_state["batch_out"] = (mode, out)
    ok = int((out["status"] == "ok").sum())
    db.add_prediction("batch-" + mode, {"rows": len(out)}, {"valid": ok}, f"Batch of {len(out)} rows ({ok} valid)")
    st.toast(f"Predicted {ok} of {len(out)} rows", icon="✅")

res = st.session_state.get("batch_out")
if res:
    mode_, out = res
    bad = int((out["status"] != "ok").sum())
    c1, c2, c3 = st.columns(3)
    c1.metric("Rows", f"{len(out):,}")
    c2.metric("Predicted", f"{len(out) - bad:,}")
    c3.metric("Invalid rows", bad)
    if bad:
        st.warning(f"{bad} row(s) have missing or out-of-range values and were skipped. Filter the 'status' column to find them.")
    ui.table(out)
    good = out[out["status"] == "ok"]
    if not good.empty:
        if mode_ == "recommend":
            vc = good["recommended_crop"].value_counts().reset_index()
            vc.columns = ["crop", "fields"]
            fig = px.bar(vc, x="crop", y="fields", title="Recommended crops across your fields", color_discrete_sequence=["#1F4D2B"])
        else:
            fig = px.histogram(good, x="predicted_yield_t_ha", nbins=25, title="Distribution of predicted yield (t/ha)", color_discrete_sequence=["#5FA05A"])
        ui.plot(ui.fig_style(fig, 340), key="batch_chart")
    ui.stretch(st.download_button, t("download_csv"), out.to_csv(index=False), "agrisense_batch_results.csv", "text/csv", key="batch_dl")
