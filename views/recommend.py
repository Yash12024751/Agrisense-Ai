import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from backend import config as C
from backend import db
from backend.predict import (LABELS, crop_probabilities, load_models, recommend_crop, soil_summary,
                             validate_crop_input)
from backend.report import build_pdf
from backend.utils import emoji, level, ph_class, pretty
from ui import t

ui.page_header(t("rec_title"), t("rec_sub"), "🌾")

KEYS = {f: f"r_{f}" for f in C.CROP_FEATURES}


def _default(f):
    v = C.CROP_RANGES[f][2]
    return float(v) if f not in ("N", "P", "K") else int(v)


def _set(values: dict):
    for f, v in values.items():
        st.session_state[KEYS[f]] = int(round(v)) if f in ("N", "P", "K") else round(float(v), 1)


def load_sample():
    crop = st.session_state.get("r_sample", "rice")
    n, p, k, tmp, hum, ph, rain = C.CROP_PROFILES[crop]
    _set(dict(N=n, P=p, K=k, temperature=tmp, humidity=hum, ph=ph, rainfall=rain))


def reset():
    _set({f: _default(f) for f in C.CROP_FEATURES})
    st.session_state.pop("rec_result", None)


# values coming from the Weather page
if "prefill" in st.session_state:
    _set(st.session_state.pop("prefill"))
for f in C.CROP_FEATURES:
    st.session_state.setdefault(KEYS[f], _default(f))


def field(f, label):
    lo, hi, _, step, unit, hlp = C.CROP_RANGES[f]
    is_int = f in ("N", "P", "K")
    return st.number_input(f"{label}{f' ({unit})' if unit else ''}", min_value=int(lo) if is_int else float(lo),
                           max_value=int(hi) if is_int else float(hi), step=int(step) if is_int else float(step),
                           key=KEYS[f], help=hlp)


with st.container(border=True):
    st.markdown("**Soil**")
    a, b, c, d = st.columns(4)
    with a:
        N = field("N", t("nitrogen"))
    with b:
        P = field("P", t("phosphorus"))
    with c:
        K = field("K", t("potassium"))
    with d:
        ph = field("ph", t("ph"))
    st.markdown("**Weather**")
    e, f_, g = st.columns(3)
    with e:
        temp = field("temperature", t("temperature"))
    with f_:
        hum = field("humidity", t("humidity"))
    with g:
        rain = field("rainfall", t("rainfall"))

    s1, s2, s3 = st.columns([2, 1.3, 1])
    with s1:
        st.selectbox("Start from typical values of", list(C.CROP_PROFILES), key="r_sample",
                     format_func=lambda c: f"{emoji(c)} {pretty(c)}", help="Fills the fields above with an example field for that crop.")
    with s2:
        st.write("")
        ui.stretch(st.button, t("sample"), on_click=load_sample, key="btn_sample")
    with s3:
        st.write("")
        ui.stretch(st.button, t("reset"), on_click=reset, key="btn_reset")

values = dict(N=N, P=P, K=K, temperature=temp, humidity=hum, ph=ph, rainfall=rain)
go_btn = ui.stretch(st.button, t("rec_btn"), type="primary", key="btn_recommend")

if go_btn:
    errors = validate_crop_input(values)
    if errors:
        for e_ in errors:
            st.error(e_)
    else:
        with st.spinner("Analysing your field..."):
            res = recommend_crop(values, top_k=3)
        st.session_state["rec_result"] = {"values": dict(values), "res": res}
        db.add_prediction("crop", values, {"top3": [(r["name"], r["confidence"]) for r in res]},
                          f"{res[0]['name']} ({res[0]['confidence']:.0f}%)")
        st.toast("Saved to history", icon="✅")

out = st.session_state.get("rec_result")
if not out:
    st.info("Set your values and press **Recommend crops**. Try *Load sample values* to see an example.", icon="👆")
    st.stop()

values, res = out["values"], out["res"]
st.caption("Results are based on the values you submitted.")
tab1, tab2, tab3 = st.tabs(["Top crops", "Why these crops", "Soil health and tips"])

with tab1:
    left, right = st.columns([1.05, 1])
    with left:
        for i, r in enumerate(res, 1):
            ideal = sum(1 for x in r["reasons"] if x["status"] == "ideal")
            ch = ui.chips([("ok" if x["status"] == "ideal" else "warn", LABELS[x["feature"]].split(" (")[0])
                           for x in r["reasons"]])
            ui.result_card(i, r["emoji"], r["name"], r["confidence"], r["fit_score"], ch)
    with right:
        prob = crop_probabilities(values).head(8)
        fig = go.Figure(go.Bar(x=prob["probability"][::-1], y=prob["crop"][::-1], orientation="h",
                               marker_color=["#E0A83B" if c == res[0]["name"] else "#5FA05A" for c in prob["crop"][::-1]],
                               text=[f"{p:.1f}%" for p in prob["probability"][::-1]], textposition="outside"))
        fig.update_layout(title="Model confidence, top 8 crops", xaxis_title="Probability (%)")
        ui.plot(ui.fig_style(fig, 360), key="rec_bar")

    # radar: your field vs the ideal field of the best crop
    best = res[0]["crop"]
    prof = load_models()[0]["profiles"]["mean"][best]
    cats = C.CROP_FEATURES
    norm = lambda f, v: (v - C.CROP_RANGES[f][0]) / (C.CROP_RANGES[f][1] - C.CROP_RANGES[f][0])
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=[norm(f, values[f]) for f in cats] + [norm(cats[0], values[cats[0]])],
                                  theta=[LABELS[f].split(" (")[0] for f in cats] + [LABELS[cats[0]].split(" (")[0]],
                                  fill="toself", name="Your field", line_color="#1F4D2B"))
    fig.add_trace(go.Scatterpolar(r=[norm(f, prof[f]) for f in cats] + [norm(cats[0], prof[cats[0]])],
                                  theta=[LABELS[f].split(" (")[0] for f in cats] + [LABELS[cats[0]].split(" (")[0]],
                                  fill="toself", name=f"Ideal for {pretty(best)}", line_color="#E0A83B", opacity=.6))
    fig.update_layout(title=f"Your field vs ideal field for {pretty(best)}", polar=dict(radialaxis=dict(visible=False)))
    ui.plot(ui.fig_style(fig, 400), key="rec_radar")

with tab2:
    for i, r in enumerate(res, 1):
        with st.expander(f"{r['emoji']} {r['name']}: {r['confidence']:.1f}% confidence", expanded=(i == 1)):
            for x in r["reasons"]:
                icon = {"ideal": "✅", "low": "⬇️", "high": "⬆️"}[x["status"]]
                st.markdown(f"{icon} {x['text']}")
            st.markdown("**Growing tips**")
            for tip in r["tips"]:
                st.markdown(f"- {tip}")

with tab3:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Nitrogen", level(values["N"], 40, 120), f"{values['N']} kg/ha", delta_color="off")
    c2.metric("Phosphorus", level(values["P"], 30, 100), f"{values['P']} kg/ha", delta_color="off")
    c3.metric("Potassium", level(values["K"], 30, 150), f"{values['K']} kg/ha", delta_color="off")
    c4.metric("Soil pH", f"{values['ph']:.1f}", ph_class(values["ph"]), delta_color="off")
    st.markdown("**Recommended actions**")
    for tip in soil_summary(values):
        st.markdown(f"- {tip}")

# downloads
st.divider()
inputs_txt = {LABELS[f]: f"{values[f]:g} {C.CROP_RANGES[f][4]}".strip() for f in C.CROP_FEATURES}
pdf = build_pdf("Crop recommendation report", inputs_txt,
                [f"#{i} {r['name']}: {r['confidence']:.1f}% confidence, field fit {r['fit_score']:.0f}/100"
                 for i, r in enumerate(res, 1)],
                soil_summary(values) + [x.replace("**", "") for x in res[0]["tips"]])
csv = pd.DataFrame([{"rank": i, "crop": r["name"], "confidence_%": r["confidence"], "fit_score": r["fit_score"],
                     **values} for i, r in enumerate(res, 1)]).to_csv(index=False)
d1, d2, _ = st.columns([1, 1, 1.4])
with d1:
    ui.stretch(st.download_button, t("download_pdf"), pdf, "agrisense_crop_report.pdf", "application/pdf", key="dl_rec_pdf")
with d2:
    ui.stretch(st.download_button, t("download_csv"), csv, "agrisense_crop_recommendation.csv", "text/csv", key="dl_rec_csv")
