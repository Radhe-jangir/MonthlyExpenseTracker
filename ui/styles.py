"""
Dark Fintech Design System for SpendWise.
Provides restrained deep-navy styling, clean KPI cards, and consistent Plotly theming.
"""

import html
import streamlit as st

from config import COLORS


def inject_custom_css() -> None:
    """Inject clean dark fintech CSS tokens and component styles."""
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {COLORS['bg_primary']};
            color: {COLORS['text_primary']};
        }}
        header[data-testid="stHeader"] {{
            background-color: rgba(11, 17, 32, 0.85);
            backdrop-filter: blur(6px);
        }}
        section[data-testid="stSidebar"] {{
            background-color: {COLORS['bg_secondary']};
            border-right: 1px solid {COLORS['border']};
        }}
        .block-container {{
            padding-top: 3.4rem;
            padding-bottom: 2rem;
            max-width: 1240px;
        }}
        .sw-header-bar {{
            padding: 0.25rem 0 0.75rem 0;
            margin-bottom: 0.75rem;
            border-bottom: 1px solid {COLORS['border']};
        }}
        div[data-testid="stHorizontalBlock"] button[kind="secondary"] {{
            background-color: {COLORS['bg_card']};
            border: 1px solid {COLORS['border']};
            color: {COLORS['text_secondary']};
            border-radius: 8px;
        }}
        div[data-testid="stHorizontalBlock"] button[kind="secondary"]:hover {{
            border-color: {COLORS['accent_primary']};
            color: {COLORS['text_primary']};
        }}
        div[data-testid="stHorizontalBlock"] button[kind="primary"] {{
            border-radius: 8px;
        }}
        .sw-title {{
            font-size: 1.45rem;
            font-weight: 700;
            color: {COLORS['text_primary']};
            margin: 0;
            letter-spacing: -0.02em;
        }}
        .sw-subtitle {{
            font-size: 0.84rem;
            color: {COLORS['text_secondary']};
            margin-top: 0.15rem;
        }}
        .sw-kpi-card {{
            background-color: {COLORS['bg_card']};
            border: 1px solid {COLORS['border']};
            border-radius: 12px;
            padding: 1rem 1.15rem;
            height: 100%;
        }}
        .sw-kpi-label {{
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {COLORS['text_secondary']};
            margin-bottom: 0.35rem;
        }}
        .sw-kpi-value {{
            font-size: 1.55rem;
            font-weight: 700;
            color: {COLORS['text_primary']};
            line-height: 1.2;
        }}
        .sw-kpi-sub {{
            font-size: 0.8rem;
            margin-top: 0.35rem;
            color: {COLORS['text_secondary']};
        }}
        .sw-accent-bar {{
            height: 3px;
            width: 36px;
            border-radius: 2px;
            margin-bottom: 0.65rem;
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
            background-color: rgba(16, 185, 129, 0.14);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.35);
        }}
        .sw-badge-warn {{
            background-color: rgba(245, 158, 11, 0.14);
            color: #FBBF24;
            border: 1px solid rgba(245, 158, 11, 0.35);
        }}
        .sw-badge-danger {{
            background-color: rgba(239, 68, 68, 0.15);
            color: #F87171;
            border: 1px solid rgba(239, 68, 68, 0.35);
        }}
        .sw-panel {{
            background-color: {COLORS['bg_card']};
            border: 1px solid {COLORS['border']};
            border-radius: 12px;
            padding: 1rem 1.2rem;
            margin-bottom: 0.9rem;
        }}
        .sw-disclaimer {{
            font-size: 0.78rem;
            color: {COLORS['text_secondary']};
            background-color: rgba(99, 102, 241, 0.08);
            border: 1px solid rgba(99, 102, 241, 0.25);
            border-radius: 8px;
            padding: 0.55rem 0.85rem;
            margin-bottom: 1rem;
        }}
        .sw-empty-card {{
            background-color: {COLORS['bg_card']};
            border: 1px dashed {COLORS['border']};
            border-radius: 12px;
            padding: 1.75rem 1.4rem;
            text-align: center;
            margin-bottom: 1rem;
        }}
        .sw-empty-title {{
            font-size: 1.15rem;
            font-weight: 700;
            color: {COLORS['text_primary']};
            margin-bottom: 0.4rem;
        }}
        .sw-empty-desc {{
            font-size: 0.9rem;
            color: {COLORS['text_secondary']};
            max-width: 620px;
            margin: 0 auto;
            line-height: 1.5;
        }}
        .sw-insight-bar {{
            background-color: rgba(56, 189, 248, 0.07);
            border: 1px solid rgba(56, 189, 248, 0.22);
            border-radius: 10px;
            padding: 0.7rem 1rem;
            font-size: 0.88rem;
            color: {COLORS['text_primary']};
            margin-bottom: 1rem;
        }}
        div[data-testid="stDataFrame"] {{
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            overflow: hidden;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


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


def render_kpi_card(label: str, value: str, subtext: str, accent_color: str) -> None:
    """Render a clean KPI metric card."""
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
    """Apply consistent dark navy styling to any Plotly figure."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(17,24,39,0.55)",
        font=dict(color=COLORS["text_primary"], size=12),
        height=height,
        margin=dict(l=16, r=16, t=36, b=16),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=COLORS["text_secondary"], size=11),
        ),
        xaxis=dict(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"]),
        yaxis=dict(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"]),
    )
    return fig
