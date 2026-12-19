"""Shared CSS snippets for the Streamlit tool pages."""

import streamlit as st

# Section banner and tab styling. Colors follow the active Streamlit theme:
# tabs get a translucent background and inherit the theme's text color,
# so they stay readable in both light and dark mode.
TABS_AND_HEADERS_CSS = """
<style>
    .module-header {
        background: linear-gradient(90deg, #0f3460 0%, #16213e 100%);
        color: white;
        padding: 0.6rem 1.2rem;
        border-radius: 8px;
        margin-bottom: 1rem;
        font-size: 1.1rem;
        font-weight: 600;
        letter-spacing: 0.5px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: rgba(128, 128, 128, 0.12);
        border-radius: 6px 6px 0 0;
        padding: 8px 20px;
        font-weight: 600;
    }
</style>
"""

# Green download button (same colors in both themes, white text).
GREEN_DOWNLOAD_BUTTON_CSS = """
<style>
div[data-testid="stDownloadButton"] button {
    background-color: #28a745;
    border-color: #28a745;
    color: white;
}
div[data-testid="stDownloadButton"] button:hover {
    background-color: #218838;
    border-color: #1e7e34;
    color: white;
}
</style>
"""


def inject_css(css: str) -> None:
    """Render a CSS snippet on the current page."""
    st.markdown(css, unsafe_allow_html=True)
