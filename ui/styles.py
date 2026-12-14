"""
SpendWise Design System (Linear / Stripe / Ramp / Notion inspired).
Supports both Dark Mode (#0B0D12 / #171B26 / #8B7CFF / #36CFC9) and Light Mode
with strict contrast rules, sticky glass navbar, smooth micro-interactions,
and responsive mobile bottom navigation.
"""

import html
import streamlit as st

from config import get_theme_palette


def get_active_theme() -> str:
    """Return active theme mode ('dark' or 'light')."""
    mode = st.session_state.get("theme_mode", "dark")
    return "light" if mode == "light" else "dark"


def get_active_palette() -> dict:
    """Return color palette dictionary for the active theme."""
    return get_theme_palette(get_active_theme())


def set_flash(message: str, icon: str = "✅") -> None:
    """Store a confirmation message to display as a toast after st.rerun()."""
    st.session_state["flash_message"] = (message, icon)


def show_flash_toast() -> None:
    """Display and clear any queued post-rerun toast notification."""
    payload = st.session_state.pop("flash_message", None)
    if payload:
        msg, icon = payload
        st.toast(msg, icon=icon)


def _dismiss_alert(alert_sig: str) -> None:
    dismissed = set(st.session_state.get("dismissed_alerts", []))
    dismissed.add(alert_sig)
    st.session_state["dismissed_alerts"] = list(dismissed)


def render_dismissible_alert(
    alert_key: str,
    message: str,
    level: str = "info",
) -> None:
    """
    Render a theme-aware notification banner with a trailing close (✕) button.
    Re-appears automatically if the message content changes.
    """
    sig = f"{alert_key}::{message}"
    dismissed = set(st.session_state.get("dismissed_alerts", []))
    if sig in dismissed:
        return

    icon_map = {
        "error": "🔴",
        "warning": "⚠️",
        "info": "ℹ️",
        "success": "✅",
    }
    cls_map = {
        "error": "sw-alert-error",
        "warning": "sw-alert-warning",
        "info": "sw-alert-info",
        "success": "sw-alert-success",
    }
    icon = icon_map.get(level, "ℹ️")
    cls_name = cls_map.get(level, "sw-alert-info")

    with st.container(key=f"sw_alert_{alert_key}"):
        col_msg, col_close = st.columns([15, 0.9], gap="small")
        with col_msg:
            st.markdown(
                f'<div class="sw-alert {cls_name}"><span>{icon}</span><span>{html.escape(message)}</span></div>',
                unsafe_allow_html=True,
            )
        with col_close:
            st.button(
                "✕",
                key=f"close_alert_{alert_key}",
                help="Dismiss notification",
                use_container_width=True,
                on_click=_dismiss_alert,
                args=(sig,),
            )


def inject_custom_css(theme_mode: str | None = None) -> None:
    """Inject complete SaaS design tokens and responsive styles for Dark or Light mode."""
    mode = theme_mode or get_active_theme()
    c = get_theme_palette(mode)
    is_light = mode == "light"
    disabled_bg = "#F1F5F9" if is_light else "#141821"
    disabled_text = "#94A3B8" if is_light else "#64748B"

    st.markdown(
        f"""
        <style>
        html {{
            scroll-behavior: smooth;
        }}
        .stApp {{
            background-color: {c['bg_primary']} !important;
            color: {c['text_primary']} !important;
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }}
        .stApp p, .stApp span, .stApp div, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
            color: inherit;
        }}
        /* Hide default Streamlit chrome & sidebar */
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
            padding-top: 0.75rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
            padding-bottom: 2.5rem !important;
            margin: 0 !important;
        }}

        /* Sticky Glassmorphic Navbar */
        .st-key-desktop_top_nav,
        .st-key-landing_sticky_nav {{
            position: sticky !important;
            top: 0 !important;
            z-index: 999 !important;
            background-color: {c['nav_glass']} !important;
            backdrop-filter: blur(12px) !important;
            -webkit-backdrop-filter: blur(12px) !important;
            border-bottom: 1px solid {c['border']} !important;
            padding: 0.55rem 0 0.45rem 0 !important;
            margin-bottom: 0.65rem !important;
        }}

        /* Primary & Secondary Buttons (guaranteed high contrast in both modes) */
        button[kind="primary"],
        div[data-testid="stFormSubmitButton"] button[kind="primary"],
        div[data-testid="stDownloadButton"] button[kind="primary"] {{
            background-color: {c['accent_primary']} !important;
            border: 1px solid {c['accent_primary']} !important;
            border-radius: 8px !important;
            color: #FFFFFF !important;
            transition: all 0.18s ease !important;
        }}
        button[kind="primary"] *,
        div[data-testid="stFormSubmitButton"] button[kind="primary"] *,
        div[data-testid="stDownloadButton"] button[kind="primary"] * {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        button[kind="primary"]:hover {{
            background-color: {c['accent_primary_hover']} !important;
            border-color: {c['accent_primary_hover']} !important;
            transform: translateY(-1px);
        }}

        button[kind="secondary"],
        div[data-testid="stFormSubmitButton"] button[kind="secondary"],
        div[data-testid="stDownloadButton"] button[kind="secondary"] {{
            background-color: {c['bg_card']} !important;
            border: 1px solid {c['border']} !important;
            border-radius: 8px !important;
            color: {c['text_primary']} !important;
            transition: all 0.18s ease !important;
        }}
        button[kind="secondary"] *,
        div[data-testid="stFormSubmitButton"] button[kind="secondary"] *,
        div[data-testid="stDownloadButton"] button[kind="secondary"] * {{
            color: {c['text_primary']} !important;
        }}
        button[kind="secondary"]:hover {{
            border-color: {c['accent_primary']} !important;
            background-color: {c['bg_elevated']} !important;
        }}

        button:disabled,
        button:disabled * {{
            background-color: {disabled_bg} !important;
            border-color: {c['border']} !important;
            color: {disabled_text} !important;
            opacity: 1 !important;
        }}

        /* Form Inputs, Selectboxes, Popovers */
        div[data-testid="stWidgetLabel"] *,
        label,
        label * {{
            color: {c['text_primary']} !important;
        }}
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"] > div,
        div[data-baseweb="select"] > div {{
            background-color: {c['bg_secondary']} !important;
            border: 1px solid {c['border_strong']} !important;
            border-radius: 8px !important;
            color: {c['text_primary']} !important;
        }}
        div[data-baseweb="input"] input,
        div[data-baseweb="base-input"] input,
        div[data-baseweb="select"] * {{
            color: {c['text_primary']} !important;
            -webkit-text-fill-color: {c['text_primary']} !important;
        }}
        div[data-baseweb="input"] input::placeholder {{
            color: {c['text_secondary']} !important;
            -webkit-text-fill-color: {c['text_secondary']} !important;
        }}
        div[data-baseweb="popover"],
        div[data-baseweb="popover"] > div,
        ul[role="listbox"] {{
            background-color: {c['bg_card']} !important;
            border: 1px solid {c['border_strong']} !important;
        }}
        li[role="option"],
        li[role="option"] * {{
            background-color: {c['bg_card']} !important;
            color: {c['text_primary']} !important;
        }}
        li[role="option"]:hover,
        li[role="option"]:hover *,
        li[aria-selected="true"],
        li[aria-selected="true"] * {{
            background-color: {c['bg_elevated']} !important;
            color: {c['accent_primary']} !important;
        }}

        /* Tabs, Expanders, Spinners, Toasts, Metrics */
        button[data-baseweb="tab"] * {{
            color: {c['text_secondary']} !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] * {{
            color: {c['accent_primary']} !important;
            font-weight: 600 !important;
        }}
        div[data-testid="stExpander"] {{
            background-color: {c['bg_card']} !important;
            border: 1px solid {c['border']} !important;
            border-radius: 12px !important;
        }}
        div[data-testid="stExpander"] summary,
        div[data-testid="stExpander"] summary * {{
            color: {c['text_primary']} !important;
        }}
        div[data-testid="stSpinner"],
        div[data-testid="stSpinner"] * {{
            color: {c['text_primary']} !important;
        }}
        div[data-testid="stToast"] {{
            background-color: {c['bg_card']} !important;
            border: 1px solid {c['border_strong']} !important;
            color: {c['text_primary']} !important;
            box-shadow: {c['shadow']} !important;
        }}
        div[data-testid="stToast"] * {{
            color: {c['text_primary']} !important;
        }}
        div[data-testid="stMetric"] {{
            background-color: {c['bg_card']} !important;
            border: 1px solid {c['border']} !important;
            border-radius: 12px !important;
            padding: 0.85rem 1rem !important;
        }}
        div[data-testid="stMetricLabel"] *,
        div[data-testid="stMetricValue"] * {{
            color: {c['text_primary']} !important;
        }}

        /* Native Streamlit Alerts (st.error / st.warning / st.info / st.success) in Dark & Light Mode */
        div[data-testid="stAlert"],
        div[data-testid="stNotification"] {{
            background-color: {c['bg_card']} !important;
            border: 1px solid {c['border_strong']} !important;
            border-radius: 10px !important;
            color: {c['text_primary']} !important;
        }}
        div[data-testid="stAlert"] *,
        div[data-testid="stNotification"] * {{
            color: {c['text_primary']} !important;
        }}

        /* Custom High-Contrast Dismissible Notification Banners */
        .sw-alert {{
            border-radius: 10px;
            padding: 0.7rem 1rem;
            font-size: 0.88rem;
            font-weight: 500;
            display: flex;
            align-items: center;
            gap: 0.55rem;
            line-height: 1.4;
        }}
        .sw-alert-error {{
            background-color: {"rgba(220, 38, 38, 0.10)" if is_light else "rgba(248, 113, 113, 0.14)"};
            border: 1px solid {"rgba(220, 38, 38, 0.38)" if is_light else "rgba(248, 113, 113, 0.42)"};
            color: {c['text_primary']};
        }}
        .sw-alert-warning {{
            background-color: {"rgba(217, 119, 6, 0.11)" if is_light else "rgba(245, 158, 11, 0.14)"};
            border: 1px solid {"rgba(217, 119, 6, 0.40)" if is_light else "rgba(245, 158, 11, 0.42)"};
            color: {c['text_primary']};
        }}
        .sw-alert-info {{
            background-color: {"rgba(109, 93, 246, 0.09)" if is_light else "rgba(139, 124, 255, 0.14)"};
            border: 1px solid {"rgba(109, 93, 246, 0.35)" if is_light else "rgba(139, 124, 255, 0.40)"};
            color: {c['text_primary']};
        }}
        .sw-alert-success {{
            background-color: {"rgba(22, 163, 74, 0.10)" if is_light else "rgba(34, 197, 94, 0.14)"};
            border: 1px solid {"rgba(22, 163, 74, 0.38)" if is_light else "rgba(34, 197, 94, 0.40)"};
            color: {c['text_primary']};
        }}
        div[class*="st-key-sw_alert_"] div[data-testid="stHorizontalBlock"] {{
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            gap: 0.4rem !important;
        }}
        div[class*="st-key-sw_alert_"] div[data-testid="stColumn"]:last-child {{
            flex: 0 0 2.5rem !important;
            min-width: 2.5rem !important;
        }}
        div[class*="st-key-sw_alert_"] div[data-testid="stColumn"]:first-child {{
            flex: 1 1 auto !important;
            min-width: 0 !important;
        }}

        /* SaaS Cards, Headers, Badges & Landing Components */
        .sw-header-bar {{
            padding: 0.15rem 0 0.7rem 0;
            margin-bottom: 0.85rem;
            border-bottom: 1px solid {c['border']};
        }}
        .sw-title {{
            font-size: 1.5rem;
            font-weight: 700;
            color: {c['text_primary']};
            margin: 0;
            letter-spacing: -0.02em;
        }}
        .sw-subtitle {{
            font-size: 0.88rem;
            color: {c['text_secondary']};
            margin-top: 0.2rem;
        }}
        .sw-kpi-card {{
            background-color: {c['bg_card']};
            border: 1px solid {c['border']};
            border-radius: 12px;
            padding: 1.05rem 1.15rem;
            height: 100%;
            box-shadow: {c['shadow']};
            transition: border-color 0.18s ease, transform 0.18s ease;
        }}
        .sw-kpi-card:hover {{
            border-color: {c['border_strong']};
            transform: translateY(-2px);
        }}
        .sw-kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.45rem;
        }}
        .sw-kpi-label {{
            font-size: 0.74rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: {c['text_secondary']};
        }}
        .sw-kpi-icon {{
            width: 30px;
            height: 30px;
            border-radius: 8px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.95rem;
            background-color: {c['bg_elevated']};
            border: 1px solid {c['border']};
        }}
        .sw-kpi-value {{
            font-size: 1.55rem;
            font-weight: 700;
            color: {c['text_primary']};
            line-height: 1.2;
            letter-spacing: -0.02em;
        }}
        .sw-kpi-sub {{
            font-size: 0.78rem;
            margin-top: 0.45rem;
            color: {c['text_secondary']};
        }}
        .sw-accent-bar {{
            height: 3px;
            width: 32px;
            border-radius: 999px;
            margin-bottom: 0.65rem;
        }}
        .sw-badge {{
            display: inline-block;
            padding: 0.18rem 0.58rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.03em;
        }}
        .sw-badge-ok {{
            background-color: rgba(34, 197, 94, 0.14);
            color: {c['success']};
            border: 1px solid rgba(34, 197, 94, 0.35);
        }}
        .sw-badge-warn {{
            background-color: rgba(245, 158, 11, 0.15);
            color: {c['warning']};
            border: 1px solid rgba(245, 158, 11, 0.38);
        }}
        .sw-badge-danger {{
            background-color: rgba(248, 113, 113, 0.15);
            color: {c['danger']};
            border: 1px solid rgba(248, 113, 113, 0.38);
        }}
        .sw-panel {{
            background-color: {c['bg_card']};
            border: 1px solid {c['border']};
            border-radius: 12px;
            padding: 1.05rem 1.2rem;
            margin-bottom: 0.85rem;
            box-shadow: {c['shadow']};
        }}
        .sw-empty-card {{
            background-color: {c['bg_card']};
            border: 1px dashed {c['border_strong']};
            border-radius: 12px;
            padding: 1.75rem 1.25rem;
            text-align: center;
            margin-bottom: 1rem;
        }}
        .sw-empty-title {{
            font-size: 1.12rem;
            font-weight: 700;
            color: {c['text_primary']};
            margin-bottom: 0.35rem;
        }}
        .sw-empty-desc {{
            font-size: 0.88rem;
            color: {c['text_secondary']};
            max-width: 560px;
            margin: 0 auto;
            line-height: 1.5;
        }}

        /* Landing Page Specific SaaS Styles */
        .sw-hero-badge {{
            display: inline-block;
            padding: 0.28rem 0.75rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            background-color: rgba(139, 124, 255, 0.14);
            color: {c['accent_primary']};
            border: 1px solid rgba(139, 124, 255, 0.32);
            margin-bottom: 1rem;
        }}
        .sw-hero-h1 {{
            font-size: 2.75rem;
            font-weight: 800;
            line-height: 1.12;
            letter-spacing: -0.03em;
            color: {c['text_primary']};
            margin: 0 0 0.9rem 0;
        }}
        .sw-hero-sub {{
            font-size: 1.05rem;
            line-height: 1.6;
            color: {c['text_secondary']};
            margin-bottom: 1.4rem;
            max-width: 560px;
        }}
        .sw-feature-card {{
            background-color: {c['bg_card']};
            border: 1px solid {c['border']};
            border-radius: 14px;
            padding: 1.35rem 1.25rem;
            height: 100%;
            box-shadow: {c['shadow']};
            transition: transform 0.2s ease, border-color 0.2s ease;
        }}
        .sw-feature-card:hover {{
            transform: translateY(-4px);
            border-color: {c['accent_primary']};
        }}
        .sw-feature-icon {{
            width: 40px;
            height: 40px;
            border-radius: 10px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background-color: rgba(139, 124, 255, 0.14);
            border: 1px solid rgba(139, 124, 255, 0.28);
            color: {c['accent_primary']};
            font-size: 1.15rem;
            margin-bottom: 0.85rem;
        }}
        .sw-feature-title {{
            font-size: 1.02rem;
            font-weight: 700;
            color: {c['text_primary']};
            margin-bottom: 0.35rem;
        }}
        .sw-feature-desc {{
            font-size: 0.88rem;
            line-height: 1.5;
            color: {c['text_secondary']};
        }}
        .sw-step-num {{
            width: 32px;
            height: 32px;
            border-radius: 999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 0.88rem;
            background-color: {c['accent_primary']};
            color: #FFFFFF;
            margin-bottom: 0.75rem;
        }}
        .sw-section-kicker {{
            font-size: 0.76rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: {c['accent_secondary']};
            margin-bottom: 0.3rem;
        }}
        .sw-section-heading {{
            font-size: 1.75rem;
            font-weight: 700;
            color: {c['text_primary']};
            letter-spacing: -0.02em;
            margin: 0 0 0.4rem 0;
        }}
        .sw-cta-banner {{
            background-color: {c['bg_card']};
            border: 1px solid {c['border_strong']};
            border-radius: 16px;
            padding: 2.2rem 1.5rem;
            text-align: center;
            box-shadow: {c['shadow']};
            margin: 1.5rem 0;
        }}
        .sw-footer {{
            border-top: 1px solid {c['border']};
            padding-top: 1.5rem;
            margin-top: 2rem;
            color: {c['text_secondary']};
            font-size: 0.85rem;
        }}
        .sw-nav-links {{
            display: flex;
            align-items: center;
            gap: 1.25rem;
            padding-top: 0.45rem;
        }}
        .sw-nav-links a {{
            color: {c['text_secondary']} !important;
            text-decoration: none !important;
            font-size: 0.88rem;
            font-weight: 500;
            transition: color 0.15s ease;
        }}
        .sw-nav-links a:hover {{
            color: {c['text_primary']} !important;
        }}
        div[data-testid="stDataFrame"] {{
            border: 1px solid {c['border']};
            border-radius: 12px;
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
                padding-top: 0.65rem !important;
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
            .sw-hero-h1 {{
                font-size: 1.95rem !important;
            }}
            .sw-nav-links {{
                display: none !important;
            }}
            .sw-kpi-card {{
                padding: 0.85rem 0.95rem;
                margin-bottom: 0.4rem;
            }}
            .sw-kpi-value {{
                font-size: 1.3rem;
            }}
            .sw-title {{
                font-size: 1.22rem;
            }}
            /* Fixed Bottom Mobile Navigation Bar (YouTube / Instagram style) */
            .st-key-mobile_bottom_nav {{
                display: block !important;
                position: fixed !important;
                bottom: 0 !important;
                left: 0 !important;
                right: 0 !important;
                width: 100% !important;
                z-index: 999999 !important;
                background-color: {c['bg_secondary']} !important;
                border-top: 1px solid {c['border']} !important;
                padding: 0.35rem 0.3rem calc(0.35rem + env(safe-area-inset-bottom)) 0.3rem !important;
                box-shadow: 0 -6px 20px rgba(0, 0, 0, 0.35) !important;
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


def render_page_header(title: str, subtitle: str = "") -> None:
    """Render a consistent SaaS page header."""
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


def render_kpi_card(
    label: str,
    value: str,
    subtext: str,
    accent_color: str | None = None,
    icon: str = "💎",
) -> None:
    """Render a refined fintech KPI metric card with icon and accent bar."""
    c = get_active_palette()
    bar = accent_color or c["accent_primary"]
    st.markdown(
        f"""
        <div class="sw-kpi-card">
            <div class="sw-accent-bar" style="background-color: {bar};"></div>
            <div class="sw-kpi-top">
                <span class="sw-kpi-label">{html.escape(label)}</span>
                <span class="sw-kpi-icon">{icon}</span>
            </div>
            <div class="sw-kpi-value">{html.escape(value)}</div>
            <div class="sw-kpi-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig, height: int = 340, theme_mode: str | None = None):
    """Apply active Dark or Light SaaS styling and readable tooltips to Plotly figures."""
    mode = theme_mode or get_active_theme()
    c = get_theme_palette(mode)
    fig.update_layout(
        paper_bgcolor=c["bg_card"],
        plot_bgcolor=c["bg_card"],
        font=dict(color=c["text_primary"], size=12),
        height=height,
        margin=dict(l=16, r=16, t=34, b=16),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=c["text_secondary"], size=11),
        ),
        hoverlabel=dict(
            bgcolor=c["bg_elevated"],
            bordercolor=c["border_strong"],
            font=dict(color=c["text_primary"], size=12),
        ),
        xaxis=dict(gridcolor=c["chart_grid"], zerolinecolor=c["border"], tickfont=dict(color=c["text_secondary"])),
        yaxis=dict(gridcolor=c["chart_grid"], zerolinecolor=c["border"], tickfont=dict(color=c["text_secondary"])),
    )
    return fig
