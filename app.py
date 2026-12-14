"""
SpendWise — Smart Monthly Expense Tracker and Personal Finance Analytics System
Main Streamlit Entry Point.
"""

from datetime import date
import streamlit as st

from config import APP_DISCLAIMER, APP_NAME, APP_TAGLINE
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


def _sync_month_from_sidebar() -> None:
    st.session_state["active_month"] = st.session_state["sidebar_month_select"]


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
        st.caption(APP_TAGLINE)
        st.divider()

        page = st.radio(
            "Navigation",
            options=[
                "Dashboard",
                "Transactions",
                "Budgets",
                "Analytics",
                "Reports",
                "Savings Goals",
            ],
            key="nav_page",
        )

        st.divider()

        selected_month = st.selectbox(
            "Reporting Month",
            options=available_months,
            index=available_months.index(st.session_state["active_month"]),
            format_func=lambda m: f"{format_month_label(m)} ({m})",
            key="sidebar_month_select",
            on_change=_sync_month_from_sidebar,
        )

        st.divider()
        st.markdown("**Demonstration Dataset**")
        st.caption("Load clearly labelled fictional INR data for testing/viva, or clear to enter your own.")

        col_s1, col_s2 = st.columns(2)
        with col_s1:
            if st.button("Load Sample", use_container_width=True, help="Loads 3 months of fictional demonstration data"):
                counts = db.seed_sample_data(reference_date=date.today(), replace_existing=True)
                st.session_state["active_month"] = curr_month
                st.success(f"Loaded {counts['transactions']} fictional txns.")
                st.rerun()
        with col_s2:
            if st.button("Clear Data", use_container_width=True, help="Clears all transactions, budgets, and goals"):
                db.clear_all_data()
                st.session_state["active_month"] = curr_month
                st.info("Database cleared.")
                st.rerun()

        st.divider()
        st.caption("Currency: INR (₹) — Record your own amounts.")
        st.caption("Independent BCA Academic Prototype")

    # Subtle top disclaimer bar
    st.markdown(f"<div class='sw-disclaimer'>{APP_DISCLAIMER}</div>", unsafe_allow_html=True)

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
