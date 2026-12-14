"""
SpendWise — Smart Monthly Expense Tracker and Personal Finance Analytics System
Main Streamlit Entry Point.
"""

from datetime import date
import streamlit as st

from config import APP_NAME
from database import SpendWiseDB
from ui.analytics_view import render_analytics
from ui.budgets import render_budgets
from ui.dashboard import render_dashboard
from ui.goals_view import render_savings_goals
from ui.reports_view import render_reports
from ui.styles import inject_custom_css
from ui.transactions import render_transactions
from utils import current_month_str, format_month_label


st.set_page_config(
    page_title=f"{APP_NAME} | Personal Finance Analytics",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)


NAV_PAGES = [
    "Dashboard",
    "Transactions",
    "Budgets",
    "Analytics",
    "Reports",
    "Savings Goals",
]


def _sync_month_from_sidebar() -> None:
    st.session_state["active_month"] = st.session_state["sidebar_month_select"]


def _set_nav_page(page_name: str) -> None:
    st.session_state["nav_page"] = page_name


def render_top_navbar(current_page: str) -> None:
    """Render a clean horizontal top navigation bar."""
    cols = st.columns([1.15] + [1.0] * len(NAV_PAGES))
    with cols[0]:
        st.markdown(
            "<div style='font-size:1.15rem; font-weight:700; padding-top:0.35rem; color:#F1F5F9;'>SpendWise</div>",
            unsafe_allow_html=True,
        )
    for idx, page_name in enumerate(NAV_PAGES, start=1):
        with cols[idx]:
            btn_type = "primary" if current_page == page_name else "secondary"
            st.button(
                page_name,
                key=f"topnav_{page_name}",
                type=btn_type,
                use_container_width=True,
                on_click=_set_nav_page,
                args=(page_name,),
            )
    st.markdown("<hr style='margin: 0.45rem 0 0.9rem 0; border-color: #24324B;'>", unsafe_allow_html=True)


def main() -> None:
    inject_custom_css()
    db = SpendWiseDB()

    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "Dashboard"

    # Build available reporting months from SQLite + current month
    available_months = db.get_available_months()
    curr_month = current_month_str()
    if curr_month not in available_months:
        available_months.insert(0, curr_month)
    available_months = sorted(set(available_months), reverse=True)

    if "active_month" not in st.session_state or st.session_state["active_month"] not in available_months:
        st.session_state["active_month"] = curr_month

    # Sidebar Navigation & Controls
    with st.sidebar:
        st.markdown(f"## {APP_NAME}")
        st.divider()

        page = st.radio(
            "Navigation",
            options=NAV_PAGES,
            label_visibility="collapsed",
            key="nav_page",
        )

        st.divider()

        selected_month = st.selectbox(
            "Month",
            options=available_months,
            index=available_months.index(st.session_state["active_month"]),
            format_func=lambda m: f"{format_month_label(m)} ({m})",
            key="sidebar_month_select",
            on_change=_sync_month_from_sidebar,
        )

        st.divider()
        st.caption("Demo Data (Fictional)")

        col_s1, col_s2 = st.columns(2)
        with col_s1:
            if st.button("Load Sample", use_container_width=True):
                db.seed_sample_data(reference_date=date.today(), replace_existing=True)
                st.session_state["active_month"] = curr_month
                st.rerun()
        with col_s2:
            if st.button("Clear Data", use_container_width=True):
                db.clear_all_data()
                st.session_state["active_month"] = curr_month
                st.rerun()

        st.divider()
        st.caption("INR (₹) • Educational Prototype")

    # Top Horizontal Navigation Bar
    render_top_navbar(page)

    # Route to selected module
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
