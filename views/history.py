import json

import pandas as pd
import plotly.express as px
import streamlit as st

import ui
from backend import db
from ui import t

ui.page_header(t("history_title"), "Every recommendation and yield prediction you run is saved here on this computer.", "🕘")

kind = st.radio("Show", ["all", "crop", "yield", "batch-recommend", "batch-yield"], horizontal=True, key="hist_kind",
                format_func=lambda k: {"all": "All", "crop": "Crop recommendations", "yield": "Yield predictions",
                                       "batch-recommend": "Batch crop", "batch-yield": "Batch yield"}[k])
hist = db.get_history(kind)
if hist.empty:
    st.info(t("no_history"), icon="🕘")
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("Saved predictions", db.count())
c2.metric("Shown", len(hist))
c3.metric("Latest", hist["ts"].iloc[0])

counts = hist["kind"].value_counts().reset_index()
counts.columns = ["type", "count"]
fig = px.bar(counts, x="type", y="count", color_discrete_sequence=["#1F4D2B"], title="Predictions by type")
ui.plot(ui.fig_style(fig, 260), key="hist_chart")


def flat(s):
    try:
        return ", ".join(f"{k}={v}" for k, v in json.loads(s).items())
    except Exception:
        return s


view = hist.assign(inputs=hist["inputs"].map(flat))[["ts", "kind", "summary", "inputs"]]
view.columns = ["Time", "Type", "Result", "Inputs"]
ui.table(view)
a, b, _ = st.columns([1, 1, 1.5])
with a:
    ui.stretch(st.download_button, t("download_csv"), view.to_csv(index=False), "agrisense_history.csv", "text/csv", key="hist_dl")
with b:
    with st.popover("Clear history"):
        st.write("This permanently deletes all saved predictions.")
        if st.button("Yes, delete everything", key="hist_clear"):
            db.clear_history()
            st.rerun()
