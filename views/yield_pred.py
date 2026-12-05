import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from backend import config as C
from backend import db
from backend.predict import compare_crops, predict_yield, sweep_yield, validate_yield_input
from backend.report import build_pdf
from ui import t

ui.page_header(t("yield_title"), t("yield_sub"), "📈")

with st.container(border=True):
    a, b, c = st.columns(3)
    with a:
        crop = st.selectbox(t("crop"), list(C.YIELD_CROPS), key="y_crop")
    with b:
        state = st.selectbox(t("state"), sorted(C.STATES), index=sorted(C.STATES).index("Uttar Pradesh"), key="y_state")
    with c:
        season = st.selectbox(t("season"), C.CROP_SEASONS[crop], key="y_season",
                              help="Only seasons in which this crop is normally grown are listed.")
    _, rain_opt, temp_opt, _ = C.YIELD_CROPS[crop]
    d, e, f = st.columns(3)
    with d:
        area = st.number_input(t("area"), 0.1, 5000.0, 2.0, 0.5, key="y_area", help="Used to compute total production.")
    with e:
        rain = st.number_input(f"{t('rainfall')} (mm, season total)", 0.0, 4000.0, float(rain_opt), 10.0, key=f"y_rain_{crop}",
                               help=f"Total rainfall during the season. Typical for {crop}: about {rain_opt} mm.")
    with f:
        temp = st.number_input(f"{t('temperature')} (°C)", 0.0, 50.0, float(temp_opt), 0.5, key=f"y_temp_{crop}",
                               help="Average season temperature.")
    g, h, i = st.columns(3)
    with g:
        fert = st.number_input(t("fertilizer"), 0.0, 500.0, 120.0, 5.0, key="y_fert", help="Total NPK fertiliser applied per hectare.")
    with h:
        pest = st.number_input(t("pesticide"), 0.0, 20.0, 2.0, 0.5, key="y_pest")
    with i:
        soil = st.slider(t("soil_quality"), 1, 10, 6, key="y_soil", help="1 = very poor, 10 = excellent (organic matter, structure, drainage).")

values = dict(crop=crop, state=state, season=season, area=area, rainfall=rain, temperature=temp,
              fertilizer=fert, pesticide=pest, soil_quality=soil)

if ui.stretch(st.button, t("yield_btn"), type="primary", key="btn_yield"):
    errors = validate_yield_input(values)
    if errors:
        for e_ in errors:
            st.error(e_)
    else:
        with st.spinner("Estimating yield..."):
            res = predict_yield(values)
        st.session_state["yield_result"] = {"values": dict(values), "res": res}
        db.add_prediction("yield", values, {k: res[k] for k in ["yield_t_ha", "low", "high", "production_t", "rating"]},
                          f"{crop} in {state}: {res['yield_t_ha']:.2f} t/ha")
        st.toast("Saved to history", icon="✅")

out = st.session_state.get("yield_result")
if not out:
    st.info("Fill in the conditions and press **Predict yield**.", icon="👆")
    st.stop()

values, res = out["values"], out["res"]
v_crop = values["crop"]
st.caption(f"Showing results for {v_crop} | {values['state']} | {values['season']}")
m1, m2, m3, m4 = st.columns(4)
m1.metric(t("predicted_yield"), f"{res['yield_t_ha']:.2f} t/ha")
m2.metric(t("expected_range"), f"{res['low']:.2f} to {res['high']:.2f}")
m3.metric(t("total_production"), f"{res['production_t']:,.1f} t", f"{res['area']:g} ha", delta_color="off")
m4.metric(t("vs_typical"), res["rating"], f"{res['vs_avg_pct']:+.0f}% vs {res['avg_crop_yield']:.2f} t/ha")

tab1, tab2, tab3, tab4 = st.tabs(["Result", "What-if analysis", "Compare crops", "Advice"])
with tab1:
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=res["yield_t_ha"], number={"suffix": " t/ha"},
        gauge={"axis": {"range": [0, max(res["high"] * 1.4, res["avg_crop_yield"] * 2)]}, "bar": {"color": "#1F4D2B"},
               "steps": [{"range": [res["low"], res["high"]], "color": "#E0A83B"}],
               "threshold": {"line": {"color": "#7A4B2A", "width": 4}, "value": res["avg_crop_yield"]}},
        title={"text": "Gold band = likely range, brown line = typical yield"}))
    ui.plot(ui.fig_style(fig, 320), key="y_gauge")

with tab2:
    st.caption("Change one input at a time and see how the predicted yield responds. Other inputs stay as entered.")
    feat = st.selectbox("Vary", ["rainfall", "fertilizer", "temperature", "soil_quality", "pesticide"], key="y_sweep_feat",
                        format_func=lambda x: x.replace("_", " ").title())
    cur = float(values[feat])
    rng_ = {"rainfall": (0, max(2.2 * cur, 300)), "fertilizer": (0, 300), "temperature": (max(5, cur - 12), min(45, cur + 12)),
            "soil_quality": (1, 10), "pesticide": (0, 10)}[feat]
    grid = np.linspace(*rng_, 40)
    sw = sweep_yield({k: values[k] for k in C.YIELD_FEATURES}, feat, grid)
    fig = go.Figure(go.Scatter(x=sw[feat], y=sw["yield_t_ha"], mode="lines", line=dict(color="#1F4D2B", width=3), name="Predicted yield"))
    fig.add_trace(go.Scatter(x=[cur], y=[res["yield_t_ha"]], mode="markers", marker=dict(size=13, color="#E0A83B"), name="Your input"))
    fig.update_layout(title=f"Yield vs {feat.replace('_', ' ')}", xaxis_title=feat.replace("_", " "), yaxis_title="Yield (t/ha)")
    ui.plot(ui.fig_style(fig, 360), key="y_sweep")
    best = sw.loc[sw["yield_t_ha"].idxmax()]
    st.write(f"Highest predicted yield in this range: **{best['yield_t_ha']:.2f} t/ha** at {feat.replace('_', ' ')} = **{best[feat]:.0f}**.")

with tab3:
    st.caption(f"Predicted yield of every crop grown in {values['season']}, using your state and conditions "
               "(rainfall and temperature are kept as entered).")
    comp = compare_crops({k: values[k] for k in C.YIELD_FEATURES})
    fig = go.Figure()
    fig.add_bar(x=comp["crop"], y=comp["predicted_yield"], name="Predicted here", marker_color="#1F4D2B")
    fig.add_bar(x=comp["crop"], y=comp["typical_yield"], name="Typical (dataset average)", marker_color="#E0A83B")
    fig.update_layout(barmode="group", yaxis_title="Yield (t/ha)", title="Crop comparison")
    ui.plot(ui.fig_style(fig, 380), key="y_comp")
    ui.table(comp.rename(columns={"crop": "Crop", "predicted_yield": "Predicted (t/ha)", "typical_yield": "Typical (t/ha)"}))

with tab4:
    for a_ in res["advice"]:
        st.markdown(f"- {a_}")
    st.markdown(f"**Growing tips for {v_crop}**")
    for tip in res["tips"]:
        st.markdown(f"- {tip}")

st.divider()
inputs_txt = {"Crop": v_crop, "State": values["state"], "Season": values["season"], "Area": f"{values['area']:g} ha",
              "Rainfall": f"{values['rainfall']:g} mm", "Temperature": f"{values['temperature']:g} C",
              "Fertiliser": f"{values['fertilizer']:g} kg/ha", "Pesticide": f"{values['pesticide']:g} kg/ha",
              "Soil quality": f"{values['soil_quality']}/10"}
pdf = build_pdf("Yield prediction report", inputs_txt,
                [f"Predicted yield: {res['yield_t_ha']:.2f} t/ha (likely {res['low']:.2f} to {res['high']:.2f})",
                 f"Total production on {res['area']:g} ha: {res['production_t']:,.1f} t",
                 f"Rating: {res['rating']} ({res['vs_avg_pct']:+.0f}% vs typical {res['avg_crop_yield']:.2f} t/ha)"],
                res["advice"] + [x.replace("**", "") for x in res["tips"]])
csv = pd.DataFrame([{**values, **{k: res[k] for k in ["yield_t_ha", "low", "high", "production_t", "rating"]}}]).to_csv(index=False)
d1, d2, _ = st.columns([1, 1, 1.4])
with d1:
    ui.stretch(st.download_button, t("download_pdf"), pdf, "agrisense_yield_report.pdf", "application/pdf", key="dl_y_pdf")
with d2:
    ui.stretch(st.download_button, t("download_csv"), csv, "agrisense_yield_prediction.csv", "text/csv", key="dl_y_csv")
