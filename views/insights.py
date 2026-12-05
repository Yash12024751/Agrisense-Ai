import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import ui
from backend import config as C
from backend.predict import load_metrics
from backend.preprocess import load_crop_data, load_yield_data
from backend.utils import pretty
from ui import t

ui.page_header(t("insights_title"), "Explore the data behind the models. Filter, hover and zoom on any chart.", "📊")


@st.cache_data(show_spinner=False)
def yield_df():
    return load_yield_data()


@st.cache_data(show_spinner=False)
def crop_df():
    return load_crop_data()


yd, cd = yield_df(), crop_df()
with st.expander("Filters for the yield charts", expanded=False):
    f1, f2, f3 = st.columns(3)
    crops = f1.multiselect("Crops", sorted(yd["crop"].unique()), default=sorted(yd["crop"].unique()))
    states = f2.multiselect("States", sorted(yd["state"].unique()), default=sorted(yd["state"].unique()))
    yr = f3.slider("Years", int(yd["year"].min()), int(yd["year"].max()), (int(yd["year"].min()), int(yd["year"].max())))
fd = yd[yd["crop"].isin(crops) & yd["state"].isin(states) & yd["year"].between(*yr)]
if fd.empty:
    st.warning("No records match these filters. Widen the crop, state or year selection.")
    st.stop()

ui.stat_grid([(f"{len(fd):,}", "Records", "after filters"), (fd["crop"].nunique(), "Crops", "in selection"),
              (fd["state"].nunique(), "States", "in selection"), (f"{fd['yield_t_ha'].mean():.2f}", "Mean yield", "tons per hectare")])

tabs = st.tabs(["Yield trends", "Crops and states", "Weather response", "Correlations", "Soil profiles", "Feature importance"])

with tabs[0]:
    g = fd.groupby(["year", "crop"], as_index=False)["yield_t_ha"].mean()
    fig = px.line(g, x="year", y="yield_t_ha", color="crop", markers=True, color_discrete_sequence=ui.COLORWAY,
                  title="Average yield by year", labels={"yield_t_ha": "Yield (t/ha)", "year": "Year"})
    ui.plot(ui.fig_style(fig, 420), key="ins_trend")
    g2 = fd.groupby("year", as_index=False)["yield_t_ha"].mean()
    fig = px.area(g2, x="year", y="yield_t_ha", title="Overall average yield", color_discrete_sequence=["#5FA05A"],
                  labels={"yield_t_ha": "Yield (t/ha)"})
    ui.plot(ui.fig_style(fig, 300), key="ins_trend2")

with tabs[1]:
    c1, c2 = st.columns(2)
    avg = fd.groupby("crop", as_index=False)["yield_t_ha"].mean().sort_values("yield_t_ha")
    with c1:
        fig = px.bar(avg, x="yield_t_ha", y="crop", orientation="h", title="Average yield by crop",
                     color_discrete_sequence=["#1F4D2B"], labels={"yield_t_ha": "Yield (t/ha)"})
        ui.plot(ui.fig_style(fig, 400), key="ins_crop_bar")
    with c2:
        fig = px.box(fd, x="crop", y="yield_t_ha", title="Yield spread by crop", color_discrete_sequence=["#5FA05A"],
                     labels={"yield_t_ha": "Yield (t/ha)"})
        ui.plot(ui.fig_style(fig, 400), key="ins_box")
    st_ = fd.groupby("state", as_index=False)["yield_t_ha"].mean().sort_values("yield_t_ha", ascending=False)
    fig = px.bar(st_, x="state", y="yield_t_ha", title="Average yield by state", color="yield_t_ha",
                 color_continuous_scale=["#E8EFD8", "#5FA05A", "#1F4D2B"], labels={"yield_t_ha": "Yield (t/ha)"})
    ui.plot(ui.fig_style(fig, 380), key="ins_state")
    piv = fd.pivot_table(index="state", columns="crop", values="yield_t_ha", aggfunc="mean")
    fig = px.imshow(piv, aspect="auto", color_continuous_scale=["#F7F3DC", "#E0A83B", "#1F4D2B"], title="State x crop yield heatmap (t/ha)")
    ui.plot(ui.fig_style(fig, 480), key="ins_heat")

with tabs[2]:
    samp = fd.sample(min(len(fd), 1800), random_state=1)
    c1, c2 = st.columns(2)
    with c1:
        fig = px.scatter(samp, x="rainfall", y="yield_t_ha", color="crop", opacity=.65, color_discrete_sequence=ui.COLORWAY,
                         title="Rainfall vs yield", labels={"rainfall": "Season rainfall (mm)", "yield_t_ha": "Yield (t/ha)"})
        ui.plot(ui.fig_style(fig, 420), key="ins_rain")
    with c2:
        fig = px.scatter(samp, x="fertilizer", y="yield_t_ha", color="crop", opacity=.65, color_discrete_sequence=ui.COLORWAY,
                         title="Fertiliser vs yield", labels={"fertilizer": "Fertiliser (kg/ha)", "yield_t_ha": "Yield (t/ha)"})
        ui.plot(ui.fig_style(fig, 420), key="ins_fert")
    one = st.selectbox("Rainfall response curve for one crop", sorted(fd["crop"].unique()), key="ins_one")
    sub = fd[fd["crop"] == one].copy()
    sub["bin"] = (sub["rainfall"] // 100) * 100
    curve = sub.groupby("bin", as_index=False)["yield_t_ha"].mean()
    fig = px.line(curve, x="bin", y="yield_t_ha", markers=True, title=f"{one}: average yield by rainfall band",
                  color_discrete_sequence=["#E0A83B"], labels={"bin": "Rainfall band start (mm)", "yield_t_ha": "Yield (t/ha)"})
    ui.plot(ui.fig_style(fig, 340), key="ins_curve")

with tabs[3]:
    num = ["rainfall", "temperature", "fertilizer", "pesticide", "soil_quality", "area_ha", "yield_t_ha"]
    num = [c for c in num if c in fd.columns]
    fig = px.imshow(fd[num].corr().round(2), text_auto=True, zmin=-1, zmax=1, aspect="auto",
                    color_continuous_scale=["#B5523B", "#F7F9F1", "#1F4D2B"], title="Correlation: yield dataset")
    ui.plot(ui.fig_style(fig, 440), key="ins_corr1")
    fig = px.imshow(cd[C.CROP_FEATURES].corr().round(2), text_auto=True, zmin=-1, zmax=1, aspect="auto",
                    color_continuous_scale=["#B5523B", "#F7F9F1", "#1F4D2B"], title="Correlation: crop recommendation dataset")
    ui.plot(ui.fig_style(fig, 440), key="ins_corr2")

with tabs[4]:
    cd2 = cd.assign(crop=cd["label"].map(pretty))
    feat = st.selectbox("Feature", C.CROP_FEATURES, key="ins_feat", format_func=lambda x: {"ph": "pH"}.get(x, x.title() if len(x) > 1 else x))
    fig = px.box(cd2, x="crop", y=feat, color_discrete_sequence=["#5FA05A"], title=f"{feat} by crop")
    ui.plot(ui.fig_style(fig, 420), key="ins_soil_box")
    fig = px.scatter(cd2, x="temperature", y="rainfall", color="crop", opacity=.7, color_discrete_sequence=ui.COLORWAY * 3,
                     title="Which crops like which climate? (temperature vs rainfall)")
    ui.plot(ui.fig_style(fig, 460), key="ins_clim")
    prof = cd2.groupby("crop")[["N", "P", "K"]].mean().round(1).reset_index()
    fig = px.bar(prof, x="crop", y=["N", "P", "K"], barmode="group", title="Average NPK by crop",
                 color_discrete_sequence=["#1F4D2B", "#E0A83B", "#7A4B2A"])
    ui.plot(ui.fig_style(fig, 400), key="ins_npk")

with tabs[5]:
    m = load_metrics()
    if not m:
        st.info("Train the models to see feature importance.")
    else:
        c1, c2 = st.columns(2)
        for col, key, title in [(c1, "crop", "Crop recommendation model"), (c2, "yield", "Yield model")]:
            imp = m[key]["feature_importance"]
            d = sorted(imp.items(), key=lambda kv: kv[1])
            fig = go.Figure(go.Bar(x=[v for _, v in d], y=[k for k, _ in d], orientation="h", marker_color="#1F4D2B"))
            fig.update_layout(title=title, xaxis_title="Importance")
            with col:
                ui.plot(ui.fig_style(fig, 380), key=f"ins_imp_{key}")
