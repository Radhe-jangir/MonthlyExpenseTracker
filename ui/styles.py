"""
Black & White Minimalist Design System for SpendWise.
High-contrast monochrome UI chrome (#000000 / #FFFFFF) with strict child-element
contrast rules (so text is never hidden), vivid Plotly chart theming, and
responsive mobile layout featuring a fixed YouTube/Instagram-style bottom navbar.
"""

import html
import streamlit as st

from config import COLORS


def inject_custom_css() -> None:
    """Inject high-contrast black-and-white CSS and responsive mobile bottom navbar."""
    st.markdown(
        f"""
        <style>
        /* Base App Surface & Typography */
        .stApp {{
            background-color: {COLORS['bg_primary']} !important;
            color: {COLORS['text_primary']} !important;
        }}
        /* Hide Streamlit built-in header, toolbar, menu, decoration, footer & sidebar for full-screen website look */
        header[data-testid="stHeader"],
        div[data-testid="stToolbar"],
        div[data-testid="stDecoration"],
        #MainMenu,
        footer,
        section[data-testid="stSidebar"],
        div[data-testid="collapsedControl"],
        button[kind="headerNoPadding"] {{
            display: none !important;
        }}
        .stMainBlockContainer,
        div[data-testid="stMainBlockContainer"],
        .block-container {{
            max-width: 100% !important;
            width: 100% !important;
            padding-top: 1rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
            padding-bottom: 2.2rem !important;
            margin: 0 !important;
        }}
        .sw-header-bar {{
            padding: 0.2rem 0 0.65rem 0;
            margin-bottom: 0.8rem;
            border-bottom: 1px solid {COLORS['border']};
        }}

        /* High-Contrast Buttons: Never hide inner <p>/<span> text */
        button[kind="primary"],
        div[data-testid="stFormSubmitButton"] button[kind="primary"],
        div[data-testid="stDownloadButton"] button[kind="primary"] {{
            background-color: #FFFFFF !important;
            border: 1px solid #FFFFFF !important;
            border-radius: 8px !important;
            color: #000000 !important;
        }}
        button[kind="primary"] *,
        div[data-testid="stFormSubmitButton"] button[kind="primary"] *,
        div[data-testid="stDownloadButton"] button[kind="primary"] * {{
            color: #000000 !important;
            font-weight: 600 !important;
        }}
        button[kind="primary"]:hover {{
            background-color: #E5E5E5 !important;
            border-color: #E5E5E5 !important;
        }}

        button[kind="secondary"],
        div[data-testid="stFormSubmitButton"] button[kind="secondary"],
        div[data-testid="stDownloadButton"] button[kind="secondary"] {{
            background-color: #121212 !important;
            border: 1px solid #333333 !important;
            border-radius: 8px !important;
            color: #F5F5F5 !important;
        }}
        button[kind="secondary"] *,
        div[data-testid="stFormSubmitButton"] button[kind="secondary"] *,
        div[data-testid="stDownloadButton"] button[kind="secondary"] * {{
            color: #F5F5F5 !important;
        }}
        button[kind="secondary"]:hover {{
            background-color: #1C1C1C !important;
            border-color: #FFFFFF !important;
        }}
        button[kind="secondary"]:hover * {{
            color: #FFFFFF !important;
        }}

        button:disabled,
        button:disabled * {{
            background-color: #141414 !important;
            border-color: #262626 !important;
            color: #737373 !important;
            opacity: 1 !important;
        }}

        /* Form Inputs, Selectboxes & Popovers (high visibility) */
        div[data-testid="stWidgetLabel"] *,
        label,
        label * {{
            color: #F5F5F5 !important;
        }}
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"] > div,
        div[data-baseweb="select"] > div {{
            background-color: #121212 !important;
            border-color: #383838 !important;
            color: #FFFFFF !important;
        }}
        div[data-baseweb="input"] input,
        div[data-baseweb="base-input"] input,
        div[data-baseweb="select"] * {{
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
        }}
        div[data-baseweb="input"] input::placeholder {{
            color: #8C8C8C !important;
            -webkit-text-fill-color: #8C8C8C !important;
        }}
        div[data-baseweb="popover"],
        div[data-baseweb="popover"] > div,
        ul[role="listbox"] {{
            background-color: #141414 !important;
            border: 1px solid #333333 !important;
        }}
        li[role="option"],
        li[role="option"] * {{
            background-color: #141414 !important;
            color: #FFFFFF !important;
        }}
        li[role="option"]:hover,
        li[role="option"]:hover *,
        li[aria-selected="true"],
        li[aria-selected="true"] * {{
            background-color: #2A2A2A !important;
            color: #FFFFFF !important;
        }}

        /* Tabs & Expanders */
        button[data-baseweb="tab"] * {{
            color: #A3A3A3 !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] * {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        div[data-testid="stExpander"] {{
            background-color: #0D0D0D !important;
            border: 1px solid #2A2A2A !important;
            border-radius: 10px !important;
        }}
        div[data-testid="stExpander"] summary,
        div[data-testid="stExpander"] summary * {{
            color: #FFFFFF !important;
        }}
        div[data-testid="stSpinner"],
        div[data-testid="stSpinner"] * {{
            color: #FFFFFF !important;
        }}
        div[data-testid="stToast"] {{
            background-color: #141414 !important;
            border: 1px solid #404040 !important;
            color: #FFFFFF !important;
        }}
        div[data-testid="stToast"] * {{
            color: #FFFFFF !important;
        }}

        /* Custom Cards & Badges */
        .sw-title {{
            font-size: 1.4rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 0;
            letter-spacing: -0.02em;
        }}
        .sw-subtitle {{
            font-size: 0.84rem;
            color: #B3B3B3;
            margin-top: 0.15rem;
        }}
        .sw-kpi-card {{
            background-color: {COLORS['bg_card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            padding: 0.95rem 1.1rem;
            height: 100%;
        }}
        .sw-kpi-label {{
            font-size: 0.74rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #B3B3B3;
            margin-bottom: 0.3rem;
        }}
        .sw-kpi-value {{
            font-size: 1.5rem;
            font-weight: 700;
            color: #FFFFFF;
            line-height: 1.2;
        }}
        .sw-kpi-sub {{
            font-size: 0.78rem;
            margin-top: 0.35rem;
            color: #A3A3A3;
        }}
        .sw-accent-bar {{
            height: 2px;
            width: 28px;
            border-radius: 2px;
            margin-bottom: 0.6rem;
        }}
        .sw-badge {{
            display: inline-block;
            padding: 0.18rem 0.55rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.03em;
        }}
        .sw-badge-ok {{
            background-color: rgba(16, 185, 129, 0.16);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.4);
        }}
        .sw-badge-warn {{
            background-color: rgba(245, 158, 11, 0.16);
            color: #FBBF24;
            border: 1px solid rgba(245, 158, 11, 0.4);
        }}
        .sw-badge-danger {{
            background-color: rgba(239, 68, 68, 0.16);
            color: #F87171;
            border: 1px solid rgba(239, 68, 68, 0.4);
        }}
        .sw-panel {{
            background-color: {COLORS['bg_card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.85rem;
        }}
        .sw-empty-card {{
            background-color: {COLORS['bg_card']};
            border: 1px dashed #383838;
            border-radius: 10px;
            padding: 1.4rem 1.1rem;
            text-align: center;
            margin-bottom: 1rem;
        }}
        .sw-empty-title {{
            font-size: 1.1rem;
            font-weight: 700;
            color: #FFFFFF;
            margin-bottom: 0.35rem;
        }}
        .sw-empty-desc {{
            font-size: 0.88rem;
            color: #B3B3B3;
            max-width: 560px;
            margin: 0 auto;
            line-height: 1.45;
        }}
        div[data-testid="stDataFrame"] {{
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            overflow: hidden;
        }}

        /* Desktop vs Mobile Navigation Visibility */
        .st-key-mobile_bottom_nav,
        .st-key-mobile_brand_bar {{
            display: none !important;
        }}

        @media (max-width: 768px) {{
            .stMainBlockContainer,
            div[data-testid="stMainBlockContainer"],
            .block-container {{
                padding-top: 0.75rem !important;
                padding-left: 0.85rem !important;
                padding-right: 0.85rem !important;
                padding-bottom: 5.5rem !important;
            }}
            .st-key-desktop_top_nav {{
                display: none !important;
            }}
            .st-key-mobile_brand_bar {{
                display: block !important;
            }}
            /* Keep Load/Clear buttons side-by-side on mobile */
            .st-key-utility_bar div[data-testid="stHorizontalBlock"] {{
                gap: 0.45rem !important;
            }}
            .sw-kpi-card {{
                padding: 0.8rem 0.9rem;
                margin-bottom: 0.4rem;
            }}
            .sw-kpi-value {{
                font-size: 1.3rem;
            }}
            .sw-title {{
                font-size: 1.2rem;
            }}
            /* YouTube / Instagram style fixed bottom navigation bar */
            .st-key-mobile_bottom_nav {{
                display: block !important;
                position: fixed !important;
                bottom: 0 !important;
                left: 0 !important;
                right: 0 !important;
                width: 100% !important;
                z-index: 999999 !important;
                background-color: #080808 !important;
                border-top: 1px solid #262626 !important;
                padding: 0.35rem 0.3rem calc(0.35rem + env(safe-area-inset-bottom)) 0.3rem !important;
                box-shadow: 0 -4px 16px rgba(0, 0, 0, 0.75) !important;
            }}
            .st-key-mobile_bottom_nav div[data-testid="stHorizontalBlock"] {{
                display: flex !important;
                flex-direction: row !important;
                flex-wrap: nowrap !important;
                gap: 0.22rem !important;
                align-items: stretch !important;
            }}
            .st-key-mobile_bottom_nav div[data-testid="stColumn"] {{
                flex: 1 1 0 !important;
                min-width: 0 !important;
                width: auto !important;
            }}
            .st-key-mobile_bottom_nav button {{
                padding: 0.28rem 0.1rem !important;
                min-height: 2.85rem !important;
                border-radius: 8px !important;
                line-height: 1.15 !important;
            }}
            .st-key-mobile_bottom_nav button p {{
                font-size: 0.68rem !important;
                white-space: pre-line !important;
                text-align: center !important;
                margin: 0 !important;
                line-height: 1.2 !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def set_flash(message: str, icon: str = "✅") -> None:
    """Store a confirmation message to display as a toast after st.rerun()."""
    st.session_state["flash_message"] = (message, icon)


def show_flash_toast() -> None:
    """Display and clear any queued post-rerun toast notification."""
    payload = st.session_state.pop("flash_message", None)
    if payload:
        msg, icon = payload
        st.toast(msg, icon=icon)


def render_page_header(title: str, subtitle: str = "") -> None:
    """Render a clean, minimal page header."""
    safe_title = html.escape(title)
    sub_html = f'<div class="sw-subtitle">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="sw-header-bar">
            <div class="sw-title">{safe_title}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtext: str, accent_color: str = "#FFFFFF") -> None:
    """Render a clean high-contrast monochrome KPI metric card."""
    st.markdown(
        f"""
        <div class="sw-kpi-card">
            <div class="sw-accent-bar" style="background-color: {accent_color};"></div>
            <div class="sw-kpi-label">{html.escape(label)}</div>
            <div class="sw-kpi-value">{html.escape(value)}</div>
            <div class="sw-kpi-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig, height: int = 340):
    """Apply clean black plot canvas with high-contrast labels and tooltips."""
    fig.update_layout(
        paper_bgcolor="#0A0A0A",
        plot_bgcolor="#0A0A0A",
        font=dict(color="#FFFFFF", size=12),
        height=height,
        margin=dict(l=16, r=16, t=36, b=16),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E5E5E5", size=11),
        ),
        hoverlabel=dict(
            bgcolor="#141414",
            bordercolor="#404040",
            font=dict(color="#FFFFFF", size=12),
        ),
        xaxis=dict(gridcolor="#1F1F1F", zerolinecolor="#333333", tickfont=dict(color="#D4D4D4")),
        yaxis=dict(gridcolor="#1F1F1F", zerolinecolor="#333333", tickfont=dict(color="#D4D4D4")),
    )
    return fig
