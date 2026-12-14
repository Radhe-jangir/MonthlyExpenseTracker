"""
Module 1: Dashboard View
Displays selected-month KPIs (income, expenses, net balance, savings rate),
on-page month selector, quick transaction entry, category-wise expense chart,
income-vs-expense chart, budget alerts, recent transactions, and friendly empty states.
"""

from datetime import date
import html
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import (
    calculate_budget_utilisation,
    calculate_expense_by_category,
    calculate_month_comparison,
    calculate_monthly_kpis,
    calculate_monthly_trends,
    filter_transactions_by_month,
    get_highest_spending_category,
)
from config import COLORS, PAYMENT_METHODS, TRANSACTION_TYPES
from database import SpendWiseDB
from ui.styles import apply_plotly_theme, render_kpi_card, render_page_header
from utils import ValidationError, current_month_str, format_inr, format_month_label


def _sync_month_from_dashboard() -> None:
    st.session_state["active_month"] = st.session_state["dashboard_month_select"]


def _go_to_page(page_name: str) -> None:
    st.session_state["nav_page"] = page_name


def _render_quick_add_form(db: SpendWiseDB, selected_month: str, key_prefix: str = "dash_quick") -> None:
    """Render an inline quick-entry form so users can log records directly from the dashboard."""
    default_day = date.today()
    if selected_month != current_month_str():
        yr, mo = map(int, selected_month.split("-"))
        default_day = date(yr, mo, 1)

    txn_type = st.radio(
        "Type",
        options=list(TRANSACTION_TYPES),
        format_func=lambda x: x.capitalize(),
        horizontal=True,
        key=f"{key_prefix}_type",
    )
    cat_df = db.get_categories(txn_type=txn_type)
    category_options = cat_df["name"].tolist() if not cat_df.empty else ["General"]

    with st.form(f"{key_prefix}_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            txn_date = st.date_input("Date", value=default_day)
        with c2:
            category = st.selectbox("Category", options=category_options)
        with c3:
            amount = st.number_input("Amount (₹)", min_value=0.0, value=0.0, step=50.0, format="%.2f")

        c4, c5 = st.columns([1, 2])
        with c4:
            payment_method = st.selectbox("Payment Method", options=list(PAYMENT_METHODS))
        with c5:
            description = st.text_input(
                "Description",
                placeholder="e.g., Lunch, Metro pass, Internship stipend",
                max_chars=160,
            )

        if st.form_submit_button("Save Transaction", type="primary", use_container_width=True):
            try:
                new_id = db.add_transaction(
                    txn_date=txn_date,
                    txn_type=txn_type,
                    category=category,
                    amount=amount,
                    payment_method=payment_method,
                    description=description,
                )
                st.session_state["active_month"] = txn_date.strftime("%Y-%m")
                st.success(f"Saved #{new_id} ({txn_type.capitalize()}: {format_inr(amount)}).")
                st.rerun()
            except ValidationError as exc:
                st.error(str(exc))


def render_dashboard(
    db: SpendWiseDB,
    selected_month: str,
    available_months: list[str] | None = None,
) -> None:
    """Render the main financial dashboard for the selected month from SQLite data."""
    if not available_months:
        available_months = db.get_available_months()
        if selected_month not in available_months:
            available_months.insert(0, selected_month)
        available_months = sorted(set(available_months), reverse=True)

    # Top Header + Inline Month Selector
    hdr_col, month_col = st.columns([3.2, 1.3])
    with hdr_col:
        render_page_header(
            f"Financial Dashboard — {format_month_label(selected_month)}",
            "Live monthly overview powered by SQLite: income, expenses, balance, savings rate, and spending charts.",
        )
    with month_col:
        st.markdown("<div style='height: 0.45rem;'></div>", unsafe_allow_html=True)
        st.selectbox(
            "Select Month",
            options=available_months,
            index=available_months.index(selected_month) if selected_month in available_months else 0,
            format_func=lambda m: f"{format_month_label(m)} ({m})",
            key="dashboard_month_select",
            on_change=_sync_month_from_dashboard,
        )

    all_txns = db.get_transactions()
    budgets_df = db.get_budgets(month=selected_month)
    kpis = calculate_monthly_kpis(all_txns, selected_month)
    month_txns = filter_transactions_by_month(all_txns, selected_month)
    comparison = calculate_month_comparison(all_txns, selected_month)

    # ------------------------------------------------------------------
    # Global Empty State (Zero transactions in SQLite)
    # ------------------------------------------------------------------
    if all_txns.empty:
        st.markdown(
            """
            <div class="sw-empty-card">
                <div class="sw-empty-title">Welcome to SpendWise — Your Personal Finance Workspace</div>
                <div class="sw-empty-desc">
                    Your SQLite ledger is currently empty. Start by logging your first income or expense below,
                    or load our clearly labelled <b>fictional demonstration dataset</b> to explore charts,
                    budget alerts, and PDF reports right away.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        act1, act2 = st.columns(2)
        with act1:
            if st.button("Load Fictional Demo Dataset (3 Months)", type="primary", use_container_width=True):
                counts = db.seed_sample_data(reference_date=date.today(), replace_existing=True)
                st.session_state["active_month"] = current_month_str()
                st.success(f"Loaded {counts['transactions']} fictional sample transactions.")
                st.rerun()
        with act2:
            st.button(
                "Open Full Transactions Ledger",
                use_container_width=True,
                on_click=_go_to_page,
                args=("Transactions",),
            )

        with st.expander("Quick Add Your First Transaction", expanded=True):
            _render_quick_add_form(db, selected_month, key_prefix="empty_quick")

        # Still show clean ₹0.00 KPI cards so metrics are always transparent
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Monthly Income", format_inr(0.0), "0 entries in SQLite", COLORS["success"])
        with k2:
            render_kpi_card("Monthly Expenses", format_inr(0.0), "0 entries in SQLite", COLORS["accent_primary"])
        with k3:
            render_kpi_card("Net Balance", format_inr(0.0), "Income minus expenses", COLORS["accent_blue"])
        with k4:
            render_kpi_card("Savings Rate", "0.0%", "No income recorded yet", COLORS["accent_secondary"])
        return

    # ------------------------------------------------------------------
    # KPI Row (Live from SQLite)
    # ------------------------------------------------------------------
    inc_sub = f"{kpis['income_count']} entry(s)"
    if comparison["income_pct_change"] is not None:
        inc_sub += f" • {comparison['income_pct_change']:+.1f}% vs {comparison['previous_month']}"

    exp_sub = f"{kpis['expense_count']} entry(s)"
    if comparison["expense_pct_change"] is not None:
        exp_sub += f" • {comparison['expense_pct_change']:+.1f}% vs {comparison['previous_month']}"

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_kpi_card(
            "Monthly Income",
            format_inr(kpis["total_income"]),
            inc_sub,
            COLORS["success"],
        )
    with col2:
        render_kpi_card(
            "Monthly Expenses",
            format_inr(kpis["total_expenses"]),
            exp_sub,
            COLORS["accent_primary"],
        )
    with col3:
        bal_color = COLORS["accent_blue"] if kpis["net_balance"] >= 0 else COLORS["danger"]
        bal_sub = "Surplus this month" if kpis["net_balance"] >= 0 else "Expenses exceed income"
        render_kpi_card(
            "Net Balance",
            format_inr(kpis["net_balance"]),
            bal_sub,
            bal_color,
        )
    with col4:
        rate_display = f"{kpis['savings_rate']:.1f}%" if kpis["has_income"] else "0.0% (No Income)"
        rate_sub = (
            "On track (20%+ target)"
            if kpis["has_income"] and kpis["savings_rate"] >= 20
            else "Zero income recorded"
            if not kpis["has_income"]
            else "Below 20% savings target"
        )
        render_kpi_card(
            "Savings Rate",
            rate_display,
            rate_sub,
            COLORS["accent_secondary"],
        )

    st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

    # Quick Insight Strip + Quick Log Expander
    top_cat = get_highest_spending_category(all_txns, month=selected_month)
    if not month_txns.empty:
        if top_cat:
            insight_msg = (
                f"<b>{html.escape(format_month_label(selected_month))} Snapshot:</b> "
                f"Top spending category is <b>{html.escape(top_cat['category'])}</b> "
                f"({format_inr(top_cat['total_amount'])}, {top_cat['share_pct']:.1f}% of monthly expenses). "
                f"Net balance stands at <b>{format_inr(kpis['net_balance'])}</b>."
            )
        else:
            insight_msg = (
                f"<b>{html.escape(format_month_label(selected_month))} Snapshot:</b> "
                f"Total income recorded is <b>{format_inr(kpis['total_income'])}</b> with no expenses logged yet."
            )
        st.markdown(f"<div class='sw-insight-bar'>{insight_msg}</div>", unsafe_allow_html=True)
    else:
        st.markdown(
            f"""
            <div class="sw-empty-card">
                <div class="sw-empty-title">No Transactions in {html.escape(format_month_label(selected_month))}</div>
                <div class="sw-empty-desc">
                    You have records in other months, but nothing logged for <b>{html.escape(selected_month)}</b> yet.
                    Use Quick Log below to record an entry for this month or switch months above.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with st.expander("Quick Log Income or Expense", expanded=month_txns.empty):
        _render_quick_add_form(db, selected_month, key_prefix="dash_quick")

    # Budget Alerts Banner (if any budgets >= 80%)
    budget_util = calculate_budget_utilisation(all_txns, budgets_df, selected_month)
    if not budget_util.empty:
        exceeded = budget_util[budget_util["status"] == "EXCEEDED"]
        warnings = budget_util[budget_util["status"] == "WARNING"]
        if not exceeded.empty:
            cats = ", ".join(
                f"{r['category']} ({r['utilisation_pct']:.0f}%)" for _, r in exceeded.iterrows()
            )
            st.error(f"Budget Exceeded Alert (100%+): {cats}")
        if not warnings.empty:
            cats = ", ".join(
                f"{r['category']} ({r['utilisation_pct']:.0f}%)" for _, r in warnings.iterrows()
            )
            st.warning(f"Budget Warning Alert (80%+): {cats}")

    # ------------------------------------------------------------------
    # Charts Row
    # ------------------------------------------------------------------
    chart_left, chart_right = st.columns(2)

    with chart_left:
        st.subheader("Category-Wise Expenses")
        cat_df = calculate_expense_by_category(all_txns, month=selected_month)
        if cat_df.empty:
            st.markdown(
                f"""
                <div class="sw-empty-card" style="padding: 2.2rem 1rem;">
                    <div class="sw-empty-title">No Expense Data for {html.escape(selected_month)}</div>
                    <div class="sw-empty-desc">
                        Log an expense entry to view your category breakdown chart. Income entries are excluded.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            palette = [
                "#6366F1",
                "#8B5CF6",
                "#38BDF8",
                "#14B8A6",
                "#F59E0B",
                "#EC4899",
                "#EF4444",
                "#3B82F6",
            ]
            fig_cat = px.pie(
                cat_df,
                names="category",
                values="total_amount",
                hole=0.52,
                color_discrete_sequence=palette,
            )
            fig_cat.update_traces(
                textposition="inside",
                textinfo="percent+label",
                hovertemplate="<b>%{label}</b><br>Spent: ₹%{value:,.2f}<br>Share: %{percent}<extra></extra>",
            )
            apply_plotly_theme(fig_cat, height=340)
            st.plotly_chart(fig_cat, use_container_width=True)

    with chart_right:
        st.subheader("Income vs Expense Comparison")
        trends_df = calculate_monthly_trends(all_txns)
        if trends_df.empty:
            fig_ie = go.Figure(
                data=[
                    go.Bar(name="Income", x=[selected_month], y=[kpis["total_income"]], marker_color=COLORS["success"]),
                    go.Bar(name="Expense", x=[selected_month], y=[kpis["total_expenses"]], marker_color=COLORS["accent_primary"]),
                ]
            )
        else:
            fig_ie = go.Figure(
                data=[
                    go.Bar(
                        name="Income",
                        x=trends_df["month"],
                        y=trends_df["income"],
                        marker_color=COLORS["success"],
                        hovertemplate="Month: %{x}<br>Income: ₹%{y:,.2f}<extra></extra>",
                    ),
                    go.Bar(
                        name="Expense",
                        x=trends_df["month"],
                        y=trends_df["expense"],
                        marker_color=COLORS["accent_primary"],
                        hovertemplate="Month: %{x}<br>Expense: ₹%{y:,.2f}<extra></extra>",
                    ),
                ]
            )
        fig_ie.update_layout(barmode="group", xaxis_title="Month", yaxis_title="Amount (₹)")
        apply_plotly_theme(fig_ie, height=340)
        st.plotly_chart(fig_ie, use_container_width=True)

    # ------------------------------------------------------------------
    # Recent Transactions Section
    # ------------------------------------------------------------------
    rec_hdr, rec_btn = st.columns([3.5, 1.2])
    with rec_hdr:
        st.subheader(f"Recent Transactions ({format_month_label(selected_month)})")
    with rec_btn:
        st.button(
            "Manage All →",
            use_container_width=True,
            on_click=_go_to_page,
            args=("Transactions",),
        )

    if month_txns.empty:
        st.caption(f"No transactions found for {format_month_label(selected_month)}.")
    else:
        recent = month_txns.head(8).copy()
        recent["Amount"] = recent["amount"].apply(format_inr)
        recent["Type"] = recent["type"].str.capitalize()
        display_df = recent[["date", "Type", "category", "payment_method", "Amount", "description"]].rename(
            columns={
                "date": "Date",
                "category": "Category",
                "payment_method": "Payment Method",
                "description": "Description",
            }
        )
        st.dataframe(display_df, use_container_width=True, hide_index=True)
