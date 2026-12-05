import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

import ui
from backend import config as C
from backend.tips import SEASON_TIPS, get_crop_tips, soil_advice
from backend.utils import emoji, pretty
from ui import t

ui.page_header(t("weather_title"), "Check the forecast for your town and get practical advice for your crop, season and soil.", "⛅")


@st.cache_data(ttl=900, show_spinner=False)
def fetch_weather(city: str):
    g = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": city, "count": 1}, timeout=8).json()
    if not g.get("results"):
        return None
    p = g["results"][0]
    w = requests.get("https://api.open-meteo.com/v1/forecast", timeout=8, params={
        "latitude": p["latitude"], "longitude": p["longitude"], "timezone": "auto", "forecast_days": 7,
        "current": "temperature_2m,relative_humidity_2m,precipitation",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum"}).json()
    return {"place": f"{p['name']}, {p.get('admin1', '')}, {p.get('country', '')}".replace(" ,", ","), "w": w}


tab1, tab2 = st.tabs(["Live weather", "Crop and soil tips"])

with tab1:
    c1, c2 = st.columns([3, 1])
    city = c1.text_input("Town or city", value="Lucknow", key="w_city", help="Powered by the free Open-Meteo service. Needs internet.")
    c2.write("")
    go_ = ui.stretch(c2.button, "Get forecast", type="primary", key="w_go")
    if go_ or st.session_state.get("w_data"):
        if go_:
            try:
                with st.spinner("Fetching forecast..."):
                    st.session_state["w_data"] = fetch_weather(city.strip())
                if st.session_state["w_data"] is None:
                    st.warning("Place not found. Check the spelling or try a larger nearby city.")
            except Exception:
                st.session_state["w_data"] = None
                st.error("Could not reach the weather service. Check your internet connection and try again. "
                         "The rest of the app works offline.")
        data = st.session_state.get("w_data")
        if data:
            cur, daily = data["w"]["current"], data["w"]["daily"]
            st.markdown(f"**{data['place']}**")
            m1, m2, m3 = st.columns(3)
            m1.metric("Temperature now", f"{cur['temperature_2m']:.1f} °C")
            m2.metric("Humidity now", f"{cur['relative_humidity_2m']:.0f} %")
            rain7 = float(sum(x or 0 for x in daily["precipitation_sum"]))
            m3.metric("Rain next 7 days", f"{rain7:.1f} mm")
            df = pd.DataFrame({"date": daily["time"], "max": daily["temperature_2m_max"], "min": daily["temperature_2m_min"],
                               "rain": daily["precipitation_sum"]})
            fig = go.Figure()
            fig.add_bar(x=df["date"], y=df["rain"], name="Rain (mm)", marker_color="#5FA05A", yaxis="y2", opacity=.55)
            fig.add_scatter(x=df["date"], y=df["max"], name="Max °C", line=dict(color="#B5523B", width=3))
            fig.add_scatter(x=df["date"], y=df["min"], name="Min °C", line=dict(color="#2F8F9D", width=3))
            fig.update_layout(title="7-day forecast", yaxis=dict(title="°C"), yaxis2=dict(title="mm", overlaying="y", side="right", showgrid=False))
            ui.plot(ui.fig_style(fig, 360), key="w_chart")
            avg_t = (sum(df["max"]) + sum(df["min"])) / (2 * len(df))
            est_rain = min(max(rain7 * 30 / 7, 20), 300)
            st.caption(f"For crop recommendation we use the 7-day average temperature ({avg_t:.1f} °C), current humidity and "
                       f"a monthly rainfall estimate ({est_rain:.0f} mm = 7-day total x 30/7).")
            if ui.stretch(st.button, "Use these values for crop recommendation", key="w_use"):
                st.session_state["prefill"] = {"temperature": min(max(avg_t, 5), 45), "humidity": min(max(cur["relative_humidity_2m"], 10), 100),
                                               "rainfall": est_rain}
                st.switch_page("views/recommend.py")
    else:
        st.info("Enter a town and press **Get forecast**.", icon="🔎")

with tab2:
    a, b = st.columns(2)
    crop = a.selectbox("Crop", sorted(C.CROP_EMOJI), format_func=lambda c: f"{emoji(c)} {pretty(c)}", index=sorted(C.CROP_EMOJI).index("rice"), key="tip_crop")
    season = b.selectbox("Season", C.SEASONS, key="tip_season")
    st.markdown(f"#### {emoji(crop)} {pretty(crop)}")
    for tip in get_crop_tips(crop):
        st.markdown(f"- {tip}")
    st.info(SEASON_TIPS[season], icon="🗓️")
    with st.expander("Add your soil and weather values for personalised advice"):
        c1, c2, c3, c4 = st.columns(4)
        N = c1.number_input("N (kg/ha)", 0, 200, 50, key="tip_N")
        P = c2.number_input("P (kg/ha)", 0, 200, 40, key="tip_P")
        K = c3.number_input("K (kg/ha)", 0, 250, 40, key="tip_K")
        ph = c4.number_input("pH", 3.5, 9.9, 6.5, 0.1, key="tip_ph")
        d1, d2, d3 = st.columns(3)
        tmp = d1.number_input("Temperature (°C)", 5.0, 45.0, 28.0, 0.5, key="tip_t")
        hum = d2.number_input("Humidity (%)", 10.0, 100.0, 70.0, 1.0, key="tip_h")
        rn = d3.number_input("Monthly rainfall (mm)", 20.0, 300.0, 100.0, 5.0, key="tip_r")
        for x in soil_advice(N, P, K, ph, tmp, hum, rn):
            st.markdown(f"- {x}")
