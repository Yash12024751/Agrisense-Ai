"""AgriSense AI - entry point. Run with:  streamlit run app.py"""
import streamlit as st

from backend import config as C
from backend.predict import load_models
import ui

st.set_page_config(page_title=C.APP_NAME, page_icon=str(C.ASSETS_DIR / "icon.svg"), layout="wide",
                   initial_sidebar_state="expanded",
                   menu_items={"About": f"{C.APP_NAME} v{C.VERSION}: {C.APP_TAGLINE}"})

with st.spinner("Loading models..."):
    load_models()   # trains automatically on first run if models/ is empty

st.logo(str(C.ASSETS_DIR / "logo.svg"), icon_image=str(C.ASSETS_DIR / "icon.svg"))

pages = [
    st.Page("views/home.py", title="Home", icon="🏡", default=True),
    st.Page("views/recommend.py", title="Crop Recommendation", icon="🌾"),
    st.Page("views/yield_pred.py", title="Yield Prediction", icon="📈"),
    st.Page("views/insights.py", title="Insights", icon="📊"),
    st.Page("views/performance.py", title="Model Performance", icon="🎯"),
    st.Page("views/batch.py", title="Batch Upload", icon="📤"),
    st.Page("views/weather_tips.py", title="Weather & Tips", icon="⛅"),
    st.Page("views/history.py", title="History", icon="🕘"),
    st.Page("views/about.py", title="About", icon="ℹ️"),
]
try:
    nav = st.navigation(pages, position="top")      # top navbar (Streamlit >= 1.46)
except TypeError:
    nav = st.navigation(pages)                       # older Streamlit: sidebar navigation

ui.sidebar()
ui.inject_theme()
nav.run()
ui.footer()
