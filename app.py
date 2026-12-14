"""
SpendWise — Smart Monthly Expense Tracker and Personal Finance Analytics System
Main Streamlit Entry Point (Desktop Top Navbar + Mobile Fixed Bottom Navbar).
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
from ui.styles import inject_custom_css, set_flash, show_flash_toast
from ui.transactions import render_transactions
from utils import current_month_str, format_month_label


st.set_page_config(
    page_title=f"{APP_NAME} | Personal Finance Analytics",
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


def _sync_month_from_top() -> None:
    st.session_state["active_month"] = st.session_state["top_month_select"]


def render_navigation_and_controls(
    current_page: str,
    available_months: list[str],
    active_month: str,
    db: SpendWiseDB,
    curr_month: str,
) -> str:
    """Render responsive top navigation (desktop), utility controls, and mobile bottom navbar."""
    # Desktop Top Navigation Bar (hidden on <=768px via CSS)
    with st.container(key="desktop_top_nav"):
        nav_cols = st.columns([1.2] + [1.0] * len(NAV_PAGES))
        with nav_cols[0]:
            st.markdown(
                f"<div style='font-size:1.2rem; font-weight:700; padding-top:0.35rem; color:#FFFFFF;'>{APP_NAME}</div>",
                unsafe_allow_html=True,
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

    # Mobile Top Brand Header (visible on <=768px via CSS)
    with st.container(key="mobile_brand_bar"):
        st.markdown(
            f"<div style='display:flex; justify-content:space-between; align-items:center; padding:0.15rem 0 0.35rem 0;'>"
            f"<span style='font-size:1.25rem; font-weight:700; color:#FFFFFF;'>{APP_NAME}</span>"
            f"<span style='font-size:0.78rem; color:#A3A3A3;'>INR (₹)</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

    # Compact Utility Row (Month Selector + Load Sample / Clear Data)
    with st.container(key="utility_bar"):
        ctrl_spacer, ctrl_month, ctrl_load, ctrl_clear = st.columns([2.4, 1.6, 0.95, 0.95])
        with ctrl_spacer:
            st.caption("INR (₹) • Independent Educational Prototype")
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
                set_flash(f"Loaded {counts['transactions']} sample transactions.")
                st.rerun()
        with ctrl_clear:
            if st.button("Clear Data", key="top_clear_data", use_container_width=True):
                with st.spinner("Clearing data..."):
                    db.clear_all_data()
                st.session_state["active_month"] = curr_month
                set_flash("All records cleared.", icon="🗑️")
                st.rerun()

    st.markdown("<hr style='margin: 0.3rem 0 0.85rem 0; border-color: #262626;'>", unsafe_allow_html=True)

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
    inject_custom_css()
    show_flash_toast()
    db = SpendWiseDB()

    if "nav_page" not in st.session_state or st.session_state["nav_page"] not in NAV_PAGES:
        st.session_state["nav_page"] = "Dashboard"

    available_months = db.get_available_months()
    curr_month = current_month_str()
    if curr_month not in available_months:
        available_months.insert(0, curr_month)
    available_months = sorted(set(available_months), reverse=True)

    if "active_month" not in st.session_state or st.session_state["active_month"] not in available_months:
        st.session_state["active_month"] = curr_month

    page = st.session_state["nav_page"]
    selected_month = render_navigation_and_controls(
        current_page=page,
        available_months=available_months,
        active_month=st.session_state["active_month"],
        db=db,
        curr_month=curr_month,
    )

    if page == "Dashboard":
        render_dashboard(db, selected_month)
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
