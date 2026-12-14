"""
Module 1: Dashboard Command Center
Displays personalized greeting, month selector, functional notifications,
4 summary KPI cards with MoM deltas, quick actions (Add Expense, Add Income,
View Transactions, Set Budget), Income vs Expenses chart, Monthly Spending Trend,
Expense Category Breakdown, Recent Transactions, and empty states.
"""

from datetime import date, datetime
import html
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import (
    calculate_budget_utilisation,
    calculate_expense_by_category,
    calculate_goals_progress,
    calculate_month_comparison,
    calculate_monthly_kpis,
    calculate_monthly_trends,
    filter_transactions_by_month,
)
from config import CHART_PALETTE, PAYMENT_METHODS, TRANSACTION_TYPES
from database import SpendWiseDB
from ui.styles import (
    apply_plotly_theme,
    get_active_palette,
    render_dismissible_alert,
    render_kpi_card,
    set_flash,
)
from utils import ValidationError, current_month_str, format_inr, format_month_label


def _greeting_text() -> str:
    hour = datetime.now().hour
    if hour < 12:
        part = "Good morning"
    elif hour < 17:
        part = "Good afternoon"
    else:
        part = "Good evening"
    name = st.session_state.get("user_display_name", "").strip()
    return f"{part}, {name}" if name else f"{part}"


def _go_to_page(page_name: str) -> None:
    st.session_state["nav_page"] = page_name


def _sync_dash_month() -> None:
    st.session_state["active_month"] = st.session_state["dash_month_select"]


def _trigger_quick_add(txn_type: str) -> None:
    st.session_state["dash_quick_type"] = txn_type
    st.session_state["dash_quick_open"] = True


def _render_quick_add_form(db: SpendWiseDB, selected_month: str, key_prefix: str = "dash_quick") -> None:
    """Render an easy-access quick transaction form directly on the dashboard."""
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
                with st.spinner("Saving transaction..."):
                    new_id = db.add_transaction(
                        txn_date=txn_date,
                        txn_type=txn_type,
                        category=category,
                        amount=amount,
                        payment_method=payment_method,
                        description=description,
                    )
                st.session_state["active_month"] = txn_date.strftime("%Y-%m")
                st.session_state["dash_quick_open"] = False
                set_flash(f"Saved #{new_id} ({txn_type.capitalize()}: {format_inr(amount)}).")
                st.rerun()
            except ValidationError as exc:
                st.error(str(exc))


def render_dashboard(
    db: SpendWiseDB,
    selected_month: str,
    available_months: list[str] | None = None,
) -> None:
    """Render the SpendWise financial command center for the selected month."""
    c = get_active_palette()
    if not available_months:
        available_months = db.get_available_months()
        if selected_month not in available_months:
            available_months.insert(0, selected_month)
        available_months = sorted(set(available_months), reverse=True)

    # Dashboard Header: Greeting + Month/Year + Month Selector
    h_left, h_right = st.columns([3.2, 1.3])
    with h_left:
        st.markdown(
            f"""
            <div class="sw-header-bar">
                <div class="sw-title">{html.escape(_greeting_text())} 👋</div>
                <div class="sw-subtitle">Financial overview for <b>{html.escape(format_month_label(selected_month))}</b></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h_right:
        st.selectbox(
            "Reporting Month",
            options=available_months,
            index=available_months.index(selected_month) if selected_month in available_months else 0,
            format_func=lambda m: f"{format_month_label(m)} ({m})",
            key="dash_month_select",
            on_change=_sync_dash_month,
        )

    all_txns = db.get_transactions()
    budgets_df = db.get_budgets(month=selected_month)
    goals_df = db.get_savings_goals()
    kpis = calculate_monthly_kpis(all_txns, selected_month)
    month_txns = filter_transactions_by_month(all_txns, selected_month)
    comparison = calculate_month_comparison(all_txns, selected_month)

    # Global Empty State
    if all_txns.empty:
        st.markdown(
            """
            <div class="sw-empty-card">
                <div class="sw-empty-title">Welcome to Your SpendWise Command Center</div>
                <div class="sw-empty-desc">
                    Your SQLite ledger has no transactions yet. Record your first income or expense below,
                    or load our clearly labelled fictional sample dataset to inspect all charts and alerts.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        act1, act2 = st.columns(2)
        with act1:
            if st.button("Load Sample Dataset", type="primary", use_container_width=True):
                with st.spinner("Loading sample dataset..."):
                    counts = db.seed_sample_data(reference_date=date.today(), replace_existing=True)
                st.session_state["active_month"] = current_month_str()
                st.session_state["dismissed_alerts"] = []
                set_flash(f"Loaded {counts['transactions']} sample transactions.")
                st.rerun()
        with act2:
            st.button(
                "Open Transactions",
                use_container_width=True,
                on_click=_go_to_page,
                args=("Transactions",),
            )

        with st.expander("Quick Add Transaction", expanded=True):
            _render_quick_add_form(db, selected_month, key_prefix="empty_quick")

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Monthly Income", format_inr(0.0), "0 entries", c["success"], "💰")
        with k2:
            render_kpi_card("Monthly Expenses", format_inr(0.0), "0 entries", c["danger"], "💸")
        with k3:
            render_kpi_card("Net Balance", format_inr(0.0), "Surplus / deficit", c["accent_primary"], "🏦")
        with k4:
            render_kpi_card("Savings Rate", "0.0%", "No income recorded", c["accent_secondary"], "📈")
        return

    # Functional Notification Area (only rendered when live alerts exist, each with a close button)
    budget_util = calculate_budget_utilisation(all_txns, budgets_df, selected_month)
    goals_prog = calculate_goals_progress(goals_df)
    if not budget_util.empty:
        exceeded = budget_util[budget_util["status"] == "EXCEEDED"]
        warnings = budget_util[budget_util["status"] == "WARNING"]
        if not exceeded.empty:
            cats = ", ".join(f"{r['category']} ({r['utilisation_pct']:.0f}%)" for _, r in exceeded.iterrows())
            render_dismissible_alert(
                f"dash_exceeded_{selected_month}",
                f"Budget Exceeded (100%+): {cats}",
                level="error",
            )
        if not warnings.empty:
            cats = ", ".join(f"{r['category']} ({r['utilisation_pct']:.0f}%)" for _, r in warnings.iterrows())
            render_dismissible_alert(
                f"dash_warning_{selected_month}",
                f"Approaching Budget Limit (80%+): {cats}",
                level="warning",
            )
    if not goals_prog.empty:
        overdue_goals = goals_prog[goals_prog["status"] == "Overdue"]
        if not overdue_goals.empty:
            g_names = ", ".join(overdue_goals["name"].tolist())
            render_dismissible_alert(
                "dash_overdue_goals",
                f"Overdue Savings Goal(s): {g_names}",
                level="warning",
            )

    # 4 Summary KPI Cards
    inc_sub = f"{kpis['income_count']} entry(s)"
    if comparison["income_pct_change"] is not None:
        inc_sub += f" • {comparison['income_pct_change']:+.1f}% vs {comparison['previous_month']}"

    exp_sub = f"{kpis['expense_count']} entry(s)"
    if comparison["expense_pct_change"] is not None:
        exp_sub += f" • {comparison['expense_pct_change']:+.1f}% vs {comparison['previous_month']}"

    bal_sub = "Surplus this month" if kpis["net_balance"] >= 0 else "Expenses exceed income"
    rate_display = f"{kpis['savings_rate']:.1f}%" if kpis["has_income"] else "0.0% (No Income)"
    rate_sub = (
        "Healthy ratio (20%+ target)"
        if kpis["has_income"] and kpis["savings_rate"] >= 20
        else "Zero income recorded"
        if not kpis["has_income"]
        else "Below 20% savings target"
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_kpi_card("Monthly Income", format_inr(kpis["total_income"]), inc_sub, c["success"], "💰")
    with col2:
        render_kpi_card("Monthly Expenses", format_inr(kpis["total_expenses"]), exp_sub, c["danger"], "💸")
    with col3:
        bal_accent = c["accent_primary"] if kpis["net_balance"] >= 0 else c["danger"]
        render_kpi_card("Net Balance", format_inr(kpis["net_balance"]), bal_sub, bal_accent, "🏦")
    with col4:
        render_kpi_card("Savings Rate", rate_display, rate_sub, c["accent_secondary"], "📈")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # Quick Actions Bar
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        st.button("+ Add Expense", key="qa_add_expense", type="primary", use_container_width=True, on_click=_trigger_quick_add, args=("expense",))
    with qa2:
        st.button("+ Add Income", key="qa_add_income", use_container_width=True, on_click=_trigger_quick_add, args=("income",))
    with qa3:
        st.button("View Transactions", key="qa_view_txns", use_container_width=True, on_click=_go_to_page, args=("Transactions",))
    with qa4:
        st.button("Set Budget", key="qa_set_budget", use_container_width=True, on_click=_go_to_page, args=("Budgets",))

    if month_txns.empty:
        render_dismissible_alert(
            f"dash_empty_month_{selected_month}",
            f"No transactions recorded for {format_month_label(selected_month)}. Log an entry below or switch months.",
            level="info",
        )

    expand_quick = bool(st.session_state.get("dash_quick_open", False) or month_txns.empty)
    with st.expander("Quick Add Transaction", expanded=expand_quick):
        _render_quick_add_form(db, selected_month, key_prefix="dash_quick")

    # Dashboard Charts Row 1: Income vs Expenses + Monthly Spending Trend
    trends_df = calculate_monthly_trends(all_txns)
    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("Income vs Expenses")
        if trends_df.empty:
            fig_ie = go.Figure(
                data=[
                    go.Bar(name="Income", x=[selected_month], y=[kpis["total_income"]], marker_color=c["chart_income"]),
                    go.Bar(name="Expenses", x=[selected_month], y=[kpis["total_expenses"]], marker_color=c["chart_expense"]),
                ]
            )
        else:
            fig_ie = go.Figure(
                data=[
                    go.Bar(
                        name="Income",
                        x=trends_df["month"],
                        y=trends_df["income"],
                        marker_color=c["chart_income"],
                        hovertemplate="Month: %{x}<br>Income: ₹%{y:,.2f}<extra></extra>",
                    ),
                    go.Bar(
                        name="Expenses",
                        x=trends_df["month"],
                        y=trends_df["expense"],
                        marker_color=c["chart_expense"],
                        hovertemplate="Month: %{x}<br>Expenses: ₹%{y:,.2f}<extra></extra>",
                    ),
                ]
            )
        fig_ie.update_layout(barmode="group", xaxis_title="Month", yaxis_title="Amount (₹)")
        apply_plotly_theme(fig_ie, height=320)
        st.plotly_chart(fig_ie, use_container_width=True)

    with c_right:
        st.subheader("Monthly Spending Trend")
        if trends_df.empty:
            st.caption("Record expenses across months to view spending trend.")
        else:
            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Scatter(
                    x=trends_df["month"],
                    y=trends_df["expense"],
                    mode="lines+markers",
                    name="Monthly Spend",
                    fill="tozeroy",
                    line=dict(color=c["accent_secondary"], width=3),
                    fillcolor="rgba(54, 207, 201, 0.14)",
                    hovertemplate="Month: %{x}<br>Spent: ₹%{y:,.2f}<extra></extra>",
                )
            )
            fig_trend.update_layout(xaxis_title="Month", yaxis_title="Expenses (₹)")
            apply_plotly_theme(fig_trend, height=320)
            st.plotly_chart(fig_trend, use_container_width=True)

    # Dashboard Charts Row 2: Expense Category Breakdown + Recent Transactions
    cat_col, rec_col = st.columns([1.05, 1.35])

    with cat_col:
        st.subheader("Expense Category Breakdown")
        cat_df = calculate_expense_by_category(all_txns, month=selected_month)
        if cat_df.empty:
            st.caption(f"No expenses in {selected_month}.")
        else:
            fig_cat = px.pie(
                cat_df,
                names="category",
                values="total_amount",
                hole=0.56,
                color_discrete_sequence=CHART_PALETTE,
            )
            fig_cat.update_traces(
                textposition="inside",
                textinfo="percent+label",
                insidetextfont=dict(color="#FFFFFF", size=11),
                outsidetextfont=dict(color=c["text_primary"], size=11),
                hovertemplate="<b>%{label}</b><br>Spent: ₹%{value:,.2f}<br>Share: %{percent}<extra></extra>",
            )
            apply_plotly_theme(fig_cat, height=340)
            st.plotly_chart(fig_cat, use_container_width=True)

    with rec_col:
        st.subheader(f"Recent Transactions ({format_month_label(selected_month)})")
        if month_txns.empty:
            st.caption(f"No transactions found for {format_month_label(selected_month)}.")
        else:
            recent = month_txns.head(7).copy()
            recent["Amount"] = recent.apply(
                lambda r: f"+{format_inr(r['amount'])}" if r["type"] == "income" else f"-{format_inr(r['amount'])}",
                axis=1,
            )
            recent["Type"] = recent["type"].str.capitalize()
            display_df = recent[["date", "Type", "category", "payment_method", "Amount", "description"]].rename(
                columns={
                    "date": "Date",
                    "category": "Category",
                    "payment_method": "Method",
                    "description": "Description",
                }
            )

            def _style_type(val: str) -> str:
                if val == "Income":
                    return f"color: {c['success']}; font-weight: 600;"
                return f"color: {c['danger']}; font-weight: 600;"

            styled = display_df.style.map(_style_type, subset=["Type", "Amount"])
            st.dataframe(styled, use_container_width=True, hide_index=True, height=310)
