"""Light/dark theme: off-white with green + silver trim, and a matching dark variant.

Streamlit's theme normally comes only from .streamlit/config.toml. To switch it from a sidebar toggle we
update the same config options at runtime and rerun; the preference is saved to .prefs.json so the app
reopens in the last mode you picked.
"""
import json
from pathlib import Path

import plotly.io as pio
import streamlit as st
from streamlit import config as _config

PREFS = Path(__file__).with_name(".prefs.json")

PALETTES = {
    "light": {
        "base": "light",
        "primaryColor": "#2E7D4F",          # green
        "backgroundColor": "#FAF8F3",       # off-white
        "secondaryBackgroundColor": "#ECEEEC",
        "textColor": "#1F2A24",
        "sidebar": "#E6E9E7",               # silver
        "silver": "#B8BEC0",
        "green": "#2E7D4F",
        "card": "#FFFFFF",
    },
    "dark": {
        "base": "dark",
        "primaryColor": "#5FBF85",
        "backgroundColor": "#141816",
        "secondaryBackgroundColor": "#232A26",
        "textColor": "#E8ECE9",
        "sidebar": "#1B201D",
        "silver": "#6E7678",
        "green": "#5FBF85",
        "card": "#1A1F1C",
    },
}


def _load_pref() -> str:
    try:
        return json.loads(PREFS.read_text()).get("mode", "light")
    except Exception:
        return "light"


def _save_pref(mode: str):
    try:
        PREFS.write_text(json.dumps({"mode": mode}))
    except Exception:
        pass


def _set_streamlit_theme(p: dict):
    for k in ("base", "primaryColor", "backgroundColor", "secondaryBackgroundColor", "textColor"):
        _config.set_option(f"theme.{k}", p[k])
    _config.set_option("theme.sidebar.backgroundColor", p["sidebar"])


def current() -> dict:
    return PALETTES[st.session_state.get("theme_mode", "light")]


def setup():
    """Call once near the top of app.py, before drawing anything else in the sidebar."""
    if "theme_mode" not in st.session_state:
        st.session_state.theme_mode = _load_pref()
        st.session_state.dark_toggle = st.session_state.theme_mode == "dark"
    p = PALETTES[st.session_state.theme_mode]
    if _config.get_option("theme.base") != p["base"]:
        _set_streamlit_theme(p)
        st.rerun()

    pio.templates.default = "plotly_dark" if p["base"] == "dark" else "plotly_white"

    st.markdown(f"""
<style>
/* green trim along the top of the window */
[data-testid="stHeader"] {{ border-top: 4px solid {p['green']}; }}
/* silver trim down the sidebar edge */
[data-testid="stSidebar"] {{ border-right: 2px solid {p['silver']}; }}
/* metric tiles as silver-edged cards with a green accent */
[data-testid="stMetricValue"] {{ font-size: clamp(1.1rem, 1.9vw, 1.9rem); }}
[data-testid="stMetric"] {{
    background: {p['card']};
    border: 1px solid {p['silver']};
    border-left: 4px solid {p['green']};
    border-radius: 10px;
    padding: 10px 14px;
}}
/* expanders and bordered containers get the silver trim */
[data-testid="stExpander"] details, [data-testid="stVerticalBlockBorderWrapper"] {{
    border-color: {p['silver']} !important;
}}
h1 {{ border-bottom: 2px solid {p['silver']}; padding-bottom: .3rem; }}
h2, h3 {{ color: {p['green']} !important; }}
</style>
""", unsafe_allow_html=True)


def toggle():
    """The dark-mode switch. Draw it in the sidebar."""
    def _flip():
        mode = "dark" if st.session_state.dark_toggle else "light"
        st.session_state.theme_mode = mode
        _save_pref(mode)
        _set_streamlit_theme(PALETTES[mode])
        st.session_state._reload = True

    st.toggle("🌙 Dark mode", key="dark_toggle", on_change=_flip)
    if st.session_state.pop("_reload", False):
        # Streamlit only re-reads the theme when the page loads, so reload it (the URL keeps the current page)
        import streamlit.components.v1 as components
        components.html("<script>window.parent.location.reload()</script>", height=0)
