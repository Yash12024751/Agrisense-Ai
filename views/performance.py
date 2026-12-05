import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import ui
from backend import config as C
from backend.predict import load_metrics, reload_models
from backend.preprocess import clean_crop_df, clean_yield_df
from backend.utils import pretty
from ui import t

ui.page_header(t("perf_title"), "How well do the two models perform on data they have never seen?", "🎯")
m = load_metrics()
if not m:
    st.warning("No metrics found. Open the Retrain tab and train the models.")
tabs = st.tabs(["Crop recommendation", "Yield prediction", "Retrain / your own data"])

if m:
    with tabs[0]:
        c = m["crop"]
        a, b, c3, d, e = st.columns(5)
        a.metric("Accuracy", f"{c['accuracy'] * 100:.2f}%")
        b.metric("Precision", f"{c['precision'] * 100:.2f}%")
        c3.metric("Recall", f"{c['recall'] * 100:.2f}%")
        d.metric("F1 score", f"{c['f1'] * 100:.2f}%")
        e.metric("5-fold CV", f"{c['cv_accuracy'] * 100:.2f}%")
        st.caption(f"Final model: {c['final_model']} | train {c['n_train']} rows, test {c['n_test']} rows, {c['n_classes']} crops")
        comp = pd.DataFrame(c["comparison"])
        l, r = st.columns([1, 1])
        with l:
            st.markdown("**Model comparison**")
            ui.table(comp)
        with r:
            fig = px.bar(comp.melt("Model", ["CV Accuracy", "Test Accuracy"]), x="Model", y="value", color="variable", barmode="group",
                         color_discrete_sequence=["#5FA05A", "#1F4D2B"], title="Accuracy by model", labels={"value": "Accuracy"})
            fig.update_yaxes(range=[max(0, comp["CV Accuracy"].min() - .05), 1])
            ui.plot(ui.fig_style(fig, 320), key="perf_cmp_crop")
        labels = [pretty(x) for x in c["classes"]]
        fig = px.imshow(c["confusion_matrix"], x=labels, y=labels, color_continuous_scale=["#F7F9F1", "#5FA05A", "#1F4D2B"],
                        labels=dict(x="Predicted", y="Actual", color="Count"), title="Confusion matrix (test set)", aspect="auto")
        ui.plot(ui.fig_style(fig, 620), key="perf_conf")
        imp = sorted(c["feature_importance"].items(), key=lambda kv: kv[1])
        fig = go.Figure(go.Bar(x=[v for _, v in imp], y=[k for k, _ in imp], orientation="h", marker_color="#E0A83B"))
        fig.update_layout(title="Feature importance", xaxis_title="Importance")
        ui.plot(ui.fig_style(fig, 330), key="perf_imp_crop")
        with st.expander("Tuned hyper-parameters"):
            st.json(c["best_params"])

    with tabs[1]:
        y = m["yield"]
        a, b, c3, d = st.columns(4)
        a.metric("R²", f"{y['r2']:.4f}")
        b.metric("RMSE (t/ha)", f"{y['rmse']:.3f}")
        c3.metric("MAE (t/ha)", f"{y['mae']:.3f}")
        d.metric("3-fold CV R²", f"{y['cv_r2']:.4f}")
        st.caption(f"Final model: {y['final_model']}. It is chosen because its trees also give a likely range for each prediction. "
                   f"Train {y['n_train']} rows, test {y['n_test']} rows.")
        comp = pd.DataFrame(y["comparison"])
        l, r = st.columns(2)
        with l:
            st.markdown("**Model comparison**")
            ui.table(comp)
        with r:
            fig = px.bar(comp, x="Model", y="R²", color_discrete_sequence=["#1F4D2B"], title="R² by model")
            ui.plot(ui.fig_style(fig, 300), key="perf_cmp_yield")
        av = pd.DataFrame(y["actual_vs_pred"])
        l, r = st.columns(2)
        with l:
            fig = px.scatter(av, x="actual", y="predicted", opacity=.6, color_discrete_sequence=["#1F4D2B"], title="Actual vs predicted yield",
                             labels={"actual": "Actual (t/ha)", "predicted": "Predicted (t/ha)"})
            mx = float(max(av.max()))
            fig.add_trace(go.Scatter(x=[0, mx], y=[0, mx], mode="lines", line=dict(color="#E0A83B", dash="dash"), name="Perfect"))
            ui.plot(ui.fig_style(fig, 380), key="perf_avp")
        with r:
            fig = px.histogram((av["predicted"] - av["actual"]), nbins=30, color_discrete_sequence=["#5FA05A"], title="Residuals (predicted - actual)")
            fig.update_layout(showlegend=False, xaxis_title="Error (t/ha)")
            ui.plot(ui.fig_style(fig, 380), key="perf_res")
        imp = sorted(y["feature_importance"].items(), key=lambda kv: kv[1])
        fig = go.Figure(go.Bar(x=[v for _, v in imp], y=[k.replace("_", " ") for k, _ in imp], orientation="h", marker_color="#E0A83B"))
        fig.update_layout(title="Feature importance", xaxis_title="Importance")
        ui.plot(ui.fig_style(fig, 340), key="perf_imp_yield")
        with st.expander("Tuned hyper-parameters"):
            st.json(y["best_params"])
    st.caption(f"Last trained: {m.get('trained_at', '-')} ({m.get('seconds', '-')} s)")

with tabs[2]:
    st.markdown("**Use your own data**")
    st.caption("Upload a real dataset to replace the bundled one, then retrain. Required columns are listed below.")
    st.code("Crop CSV : " + ", ".join(C.CROP_FEATURES + [C.CROP_TARGET]) + "\nYield CSV: " + ", ".join(C.YIELD_FEATURES + [C.YIELD_TARGET]), language="text")
    kind = st.radio("Dataset type", ["Crop recommendation", "Yield"], horizontal=True, key="perf_kind")
    up = st.file_uploader("CSV file", type=["csv"], key="perf_upload")
    if up is not None:
        try:
            raw = pd.read_csv(up)
            cleaned = clean_crop_df(raw) if kind.startswith("Crop") else clean_yield_df(raw)
            st.success(f"Valid dataset: {len(cleaned):,} usable rows after cleaning.")
            ui.table(cleaned.head(8))
            if st.button("Save as active dataset", key="perf_save"):
                (C.CROP_CSV if kind.startswith("Crop") else C.YIELD_CSV).write_bytes(up.getvalue())
                st.toast("Dataset saved. Now retrain below.", icon="💾")
        except Exception as ex:
            st.error(f"Could not use this file: {ex}")
    st.divider()
    st.markdown("**Retrain models**")
    full = st.checkbox("Full hyper-parameter search (slower, about 2 minutes)", value=False, key="perf_full")
    regen = st.checkbox("Regenerate the bundled synthetic data first", value=False, key="perf_regen",
                        help="Overwrites data/crop_recommendation.csv and data/crop_yield.csv.")
    if ui.stretch(st.button, "Retrain now", type="primary", key="perf_train"):
        from backend.data_gen import ensure_data
        from backend.train import train_all
        with st.spinner("Training models. This can take a minute..."):
            if regen:
                ensure_data(force=True)
            train_all(tune=full)
            reload_models()
            st.cache_data.clear()
        st.success("Training finished. Metrics and predictions now use the new models.")
        st.rerun()
