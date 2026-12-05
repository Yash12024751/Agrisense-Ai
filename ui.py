"""Shared UI helpers: theme/CSS, hero, cards, footer, chart styling, wrappers."""
import html

import plotly.graph_objects as go
import streamlit as st

from backend import config as C
from backend.i18n import translate

COLORWAY = ["#1F4D2B", "#E0A83B", "#5FA05A", "#7A4B2A", "#2F8F9D", "#B5523B", "#8DB36B", "#C9B458"]


def t(key: str) -> str:
    return translate(key, st.session_state.get("lang", "en"))


def is_dark() -> bool:
    return bool(st.session_state.get("dark", False))


def inject_theme():
    css = (C.ASSETS_DIR / "style.css").read_text(encoding="utf-8")
    if is_dark():
        css += (C.ASSETS_DIR / "dark.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def stretch(fn, *args, **kwargs):
    """Call a Streamlit widget at full width on old and new Streamlit versions."""
    try:
        return fn(*args, width="stretch", **kwargs)
    except TypeError:
        return fn(*args, use_container_width=True, **kwargs)


def plot(fig, key=None):
    return stretch(st.plotly_chart, fig, key=key, config={"displaylogo": False})


def table(df, **kw):
    return stretch(st.dataframe, df, hide_index=True, **kw)


def fig_style(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_dark" if is_dark() else "plotly_white", height=height, colorway=COLORWAY,
        margin=dict(l=8, r=8, t=50, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Source Sans 3, sans-serif", size=13), title_font=dict(size=16),
        legend=dict(orientation="h", yanchor="bottom", y=-0.35, xanchor="left", x=0),
    )
    return fig


def esc(x) -> str:
    return html.escape(str(x))


def hero(title: str, sub: str):
    st.html(f'<div class="ag-hero"><h1>{esc(title)}</h1><p>{esc(sub)}</p></div>')


def page_header(title: str, sub: str, icon: str = ""):
    st.html(f'<div class="ag-page"><h1>{icon} {esc(title)}</h1><p>{esc(sub)}</p></div>')


def stat_grid(items):
    """items: (value, label, note)"""
    cards = "".join(
        f'<div class="ag-card ag-stat"><div class="v">{esc(v)}</div><div class="l">{esc(l)}</div>'
        f'<div class="n">{esc(n)}</div></div>' for v, l, n in items)
    st.html(f'<div class="ag-grid">{cards}</div>')


def card_grid(items, wide=True):
    """items: (icon, title, text)"""
    cards = "".join(f'<div class="ag-card"><span class="ag-icon">{i}</span><h4>{esc(h)}</h4><p>{esc(p)}</p></div>'
                    for i, h, p in items)
    st.html(f'<div class="ag-grid {"wide" if wide else ""}">{cards}</div>')


def chips(items):
    """items: (status, text) with status ok / warn / bad"""
    return "".join(f'<span class="ag-chip {s}">{esc(x)}</span>' for s, x in items)


def result_card(rank, emoji, name, pct, fit, chips_html):
    st.html(
        f'<div class="ag-result {"first" if rank == 1 else ""}"><span class="rank">#{rank} match</span>'
        f'<div><span class="pct">{pct:.1f}%</span><span class="name">{emoji} {esc(name)}</span></div>'
        f'<div class="ag-bar"><span style="width:{min(max(pct, 2), 100):.0f}%"></span></div>'
        f'<div class="rank">Field fit score: {fit:.0f}/100</div><div style="margin-top:.4rem">{chips_html}</div></div>')


def footer():
    n_models = 2
    st.html(f"""
<div class="ag-footer"><div class="cols">
<div><h5>{C.APP_NAME}</h5><p>{C.APP_TAGLINE}. Built with Python, scikit-learn, Streamlit and Plotly.</p></div>
<div><h5>Explore</h5><ul><li>Crop recommendation</li><li>Yield prediction</li><li>Insights and model performance</li><li>Batch predictions and reports</li></ul></div>
<div><h5>Project</h5><ul><li>{esc(C.COLLEGE)}</li><li>Guide: {esc(C.GUIDE_NAME)}</li><li>Version {C.VERSION} | {n_models} ML models</li></ul></div>
</div><div class="base">{esc(t('footer_note'))}</div></div>""")


def sidebar():
    """Sidebar: settings, quick facts and shortcuts."""
    from backend import db
    from backend.predict import load_metrics
    with st.sidebar:
        st.markdown(f"### 🌱 {C.APP_NAME}")
        st.caption(C.APP_TAGLINE)
        st.divider()
        st.markdown(f"**{t('settings')}**")
        lang = st.radio(t("language"), ["English", "हिन्दी"], horizontal=True,
                        index=0 if st.session_state.get("lang", "en") == "en" else 1, key="lang_radio")
        st.session_state["lang"] = "en" if lang == "English" else "hi"
        st.session_state["dark"] = st.toggle(t("dark_mode"), value=st.session_state.get("dark", False))
        st.divider()
        m = load_metrics()
        st.markdown(f"**{t('quick_facts')}**")
        if m:
            st.metric("Crop model accuracy", f"{m['crop']['accuracy'] * 100:.1f}%")
            st.metric("Yield model R²", f"{m['yield']['r2']:.3f}")
        st.metric(t("saved_preds"), db.count())
        st.divider()
        st.page_link("views/recommend.py", label="Recommend a crop", icon="🌾")
        st.page_link("views/yield_pred.py", label="Predict yield", icon="📈")
        st.page_link("views/batch.py", label="Upload CSV", icon="📤")
        st.caption("Tip: on a phone, tap the menu icon (top left) to open this panel.")
