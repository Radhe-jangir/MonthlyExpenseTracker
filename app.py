"""
SpendWise — Smart Monthly Expense Tracker and Personal Finance Analytics System
Main Entry Point: Public Landing Page + Full SaaS Command Center
(Dark/Light Theme Toggle, Sticky Desktop Top Navbar, Mobile Fixed Bottom Navbar).
"""

from datetime import date
import streamlit as st

from config import APP_NAME
from database import SpendWiseDB
from ui.analytics_view import render_analytics
from ui.budgets import render_budgets
from ui.dashboard import render_dashboard
from ui.goals_view import render_savings_goals
from ui.landing import render_landing_page
from ui.reports_view import render_reports
from ui.styles import (
    get_active_palette,
    get_active_theme,
    inject_custom_css,
    set_flash,
    show_flash_toast,
)
from ui.transactions import render_transactions
from utils import current_month_str, format_month_label


st.set_page_config(
    page_title=f"{APP_NAME} | Spend Smart. Save Better. Live Better.",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="collapsed",
)

NAV_PAGES = [
    "Dashboard",
    "Transactions",
    "Budgets",
    "Analytics",
    "Reports",
    "Savings Goals",
]

MOBILE_NAV_ITEMS = [
    ("Dashboard", "🏠\nHome"),
    ("Transactions", "💳\nTxns"),
    ("Budgets", "🎯\nBudget"),
    ("Analytics", "📈\nStats"),
    ("Reports", "📄\nReports"),
    ("Savings Goals", "🏆\nGoals"),
]


def _set_nav_page(page_name: str) -> None:
    st.session_state["nav_page"] = page_name


def _go_landing() -> None:
    st.session_state["view_mode"] = "landing"


def _toggle_theme() -> None:
    curr = get_active_theme()
    st.session_state["theme_mode"] = "light" if curr == "dark" else "dark"


def _sync_month_from_top() -> None:
    st.session_state["active_month"] = st.session_state["top_month_select"]


def render_app_navigation(
    current_page: str,
    available_months: list[str],
    active_month: str,
    db: SpendWiseDB,
    curr_month: str,
) -> str:
    """Render sticky desktop navbar, theme toggle, demo/clear controls, and mobile bottom navbar."""
    c = get_active_palette()
    theme_mode = get_active_theme()
    theme_btn_label = "☀️ Light" if theme_mode == "dark" else "🌙 Dark"

    # Desktop Sticky Top Navigation Bar (hidden on <=768px via CSS)
    with st.container(key="desktop_top_nav"):
        nav_cols = st.columns([1.25] + [1.0] * len(NAV_PAGES) + [0.85])
        with nav_cols[0]:
            st.button(
                f"₹ {APP_NAME}",
                key="nav_brand_home",
                use_container_width=True,
                help="Return to Landing Page",
                on_click=_go_landing,
            )
        for idx, page_name in enumerate(NAV_PAGES, start=1):
            with nav_cols[idx]:
                btn_type = "primary" if current_page == page_name else "secondary"
                st.button(
                    page_name,
                    key=f"topnav_{page_name}",
                    type=btn_type,
                    use_container_width=True,
                    on_click=_set_nav_page,
                    args=(page_name,),
                )
        with nav_cols[-1]:
            st.button(theme_btn_label, key="app_theme_toggle", use_container_width=True, on_click=_toggle_theme)

    # Mobile Top Brand Header (visible on <=768px via CSS)
    with st.container(key="mobile_brand_bar"):
        mb1, mb2, mb3 = st.columns([2, 1, 1])
        with mb1:
            st.markdown(
                f"<div style='font-size:1.15rem; font-weight:700; padding-top:0.25rem; color:{c['text_primary']};'>₹ {APP_NAME}</div>",
                unsafe_allow_html=True,
            )
        with mb2:
            st.button("Home", key="mob_go_landing", use_container_width=True, on_click=_go_landing)
        with mb3:
            st.button(theme_btn_label, key="mob_theme_toggle", use_container_width=True, on_click=_toggle_theme)

    # Compact Utility Row (Month Selector + Load Sample / Safe Clear Data)
    with st.container(key="utility_bar"):
        ctrl_spacer, ctrl_month, ctrl_load, ctrl_clear = st.columns([2.3, 1.6, 0.95, 0.95])
        with ctrl_spacer:
            st.caption("Spend Smart. Save Better. Live Better. • INR (₹)")
        with ctrl_month:
            selected_month = st.selectbox(
                "Month",
                options=available_months,
                index=available_months.index(active_month),
                format_func=lambda m: f"{format_month_label(m)} ({m})",
                key="top_month_select",
                label_visibility="collapsed",
                on_change=_sync_month_from_top,
            )
        with ctrl_load:
            if st.button("Load Sample", key="top_load_sample", use_container_width=True):
                with st.spinner("Loading sample dataset..."):
                    counts = db.seed_sample_data(reference_date=date.today(), replace_existing=True)
                st.session_state["active_month"] = curr_month
                st.session_state["confirm_clear"] = False
                st.session_state["dismissed_alerts"] = []
                set_flash(f"Loaded {counts['transactions']} sample transactions.")
                st.rerun()
        with ctrl_clear:
            if st.button("Clear Data", key="top_clear_data", use_container_width=True):
                st.session_state["confirm_clear"] = not st.session_state.get("confirm_clear", False)
                st.rerun()

    # Safe Clear Data Confirmation Prompt
    if st.session_state.get("confirm_clear", False):
        with st.container(border=True):
            cc1, cc2, cc3 = st.columns([3.2, 1.1, 0.9])
            with cc1:
                st.markdown(
                    f'<div class="sw-alert sw-alert-warning"><span>⚠️</span><span>Confirm clearing all transactions, budgets, and savings goals from SQLite?</span></div>',
                    unsafe_allow_html=True,
                )
            with cc2:
                if st.button("Confirm Clear", key="confirm_clear_yes", type="primary", use_container_width=True):
                    with st.spinner("Clearing database..."):
                        db.clear_all_data()
                    st.session_state["active_month"] = curr_month
                    st.session_state["confirm_clear"] = False
                    set_flash("All records cleared.", icon="🗑️")
                    st.rerun()
            with cc3:
                if st.button("Cancel", key="confirm_clear_no", use_container_width=True):
                    st.session_state["confirm_clear"] = False
                    st.rerun()

    # Mobile Fixed Bottom Navigation Bar (YouTube / Instagram style, visible on <=768px via CSS)
    with st.container(key="mobile_bottom_nav"):
        m_cols = st.columns(len(MOBILE_NAV_ITEMS))
        for idx, (page_name, short_label) in enumerate(MOBILE_NAV_ITEMS):
            with m_cols[idx]:
                btn_type = "primary" if current_page == page_name else "secondary"
                st.button(
                    short_label,
                    key=f"mobnav_{page_name}",
                    type=btn_type,
                    use_container_width=True,
                    on_click=_set_nav_page,
                    args=(page_name,),
                )

    return selected_month


def main() -> None:
    if "theme_mode" not in st.session_state:
        st.session_state["theme_mode"] = "dark"
    if "view_mode" not in st.session_state:
        st.session_state["view_mode"] = "landing"
    if "nav_page" not in st.session_state or st.session_state["nav_page"] not in NAV_PAGES:
        st.session_state["nav_page"] = "Dashboard"

    inject_custom_css(get_active_theme())
    show_flash_toast()
    db = SpendWiseDB()

    if st.session_state["view_mode"] == "landing":
        render_landing_page(db)
        return

    available_months = db.get_available_months()
    curr_month = current_month_str()
    if curr_month not in available_months:
        available_months.insert(0, curr_month)
    available_months = sorted(set(available_months), reverse=True)

    if "active_month" not in st.session_state or st.session_state["active_month"] not in available_months:
        st.session_state["active_month"] = curr_month

    page = st.session_state["nav_page"]
    selected_month = render_app_navigation(
        current_page=page,
        available_months=available_months,
        active_month=st.session_state["active_month"],
        db=db,
        curr_month=curr_month,
    )

    if page == "Dashboard":
        render_dashboard(db, selected_month, available_months)
    elif page == "Transactions":
        render_transactions(db, selected_month)
    elif page == "Budgets":
        render_budgets(db, selected_month)
    elif page == "Analytics":
        render_analytics(db, selected_month)
    elif page == "Reports":
        render_reports(db, selected_month)
    elif page == "Savings Goals":
        render_savings_goals(db)


if __name__ == "__main__":
    main()
