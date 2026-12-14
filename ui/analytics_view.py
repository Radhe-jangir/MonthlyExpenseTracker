"""
Module 4: Analytics Dashboard (Pandas + Plotly)
Provides monthly spending trends, category-wise spending, income vs expense
comparison, payment method breakdown, highest spending category, average daily
spending, savings percentage, and month-to-month comparison from actual SQLite data.
"""

from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import (
    calculate_category_month_comparison,
    calculate_daily_expense_trend,
    calculate_expense_averages,
    calculate_expense_by_category,
    calculate_month_comparison,
    calculate_monthly_kpis,
    calculate_monthly_trends,
    filter_transactions_by_month,
    get_highest_spending_category,
)
from config import CHART_PALETTE
from database import SpendWiseDB
from ui.styles import (
    apply_plotly_theme,
    get_active_palette,
    render_kpi_card,
    render_page_header,
)
from utils import format_inr, format_month_label


def _default_prev_month(month_str: str) -> str:
    dt = datetime.strptime(month_str, "%Y-%m")
    if dt.month == 1:
        return f"{dt.year - 1:04d}-12"
    return f"{dt.year:04d}-{dt.month - 1:02d}"


def render_analytics(db: SpendWiseDB, selected_month: str) -> None:
    """Render interactive analytics dashboard computed strictly from actual SQLite data."""
    c = get_active_palette()
    render_page_header(
        f"Analytics — {format_month_label(selected_month)}",
        "Deep insights into monthly trends, category shares, daily averages, and savings rate.",
    )

    all_txns = db.get_transactions()
    if all_txns.empty:
        st.markdown(
            """
            <div class="sw-empty-card">
                <div class="sw-empty-title">No Transaction Data to Analyze Yet</div>
                <div class="sw-empty-desc">
                    Add income and expense records in <b>Transactions</b> or click <b>Load Sample</b>
                    to explore interactive spending trends, category breakdowns, and comparisons.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    trends_df = calculate_monthly_trends(all_txns)
    recorded_months = sorted(trends_df["month"].tolist(), reverse=True)
    default_prev = _default_prev_month(selected_month)
    compare_choices = list(dict.fromkeys([default_prev] + [m for m in recorded_months if m != selected_month]))
    if not compare_choices:
        compare_choices = [default_prev]

    cmp_col1, cmp_col2 = st.columns([3, 1.3])
    with cmp_col1:
        st.caption(f"Analyzing **{format_month_label(selected_month)} ({selected_month})** across {len(all_txns)} SQLite transaction(s).")
    with cmp_col2:
        compare_month = st.selectbox(
            "Compare Against Month",
            options=compare_choices,
            index=0,
            format_func=lambda m: f"{format_month_label(m)} ({m})",
            key="analytics_compare_month",
        )

    kpis = calculate_monthly_kpis(all_txns, selected_month)
    comparison = calculate_month_comparison(all_txns, selected_month, previous_month=compare_month)
    cat_comparison_df = calculate_category_month_comparison(all_txns, selected_month, compare_month)
    top_cat = get_highest_spending_category(all_txns, month=selected_month)
    averages = calculate_expense_averages(all_txns, month=selected_month)
    cat_df = calculate_expense_by_category(all_txns, month=selected_month)
    daily_df = calculate_daily_expense_trend(all_txns, month=selected_month)

    # Top Insight KPIs (Highest Category, Average Daily Spending, Savings Percentage, MoM Expense)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if top_cat:
            render_kpi_card(
                "Highest Spending Category",
                top_cat["category"],
                f"{format_inr(top_cat['total_amount'])} ({top_cat['share_pct']:.1f}% of expenses)",
                c["accent_primary"],
                "🏷️",
            )
        else:
            render_kpi_card(
                "Highest Spending Category",
                "None",
                f"No expenses in {selected_month}",
                c["accent_primary"],
                "🏷️",
            )

    with c2:
        render_kpi_card(
            "Average Daily Spending",
            format_inr(averages["avg_daily_expense"]),
            f"Monthly avg: {format_inr(averages['avg_monthly_expense'])}",
            c["accent_blue"],
            "📅",
        )

    with c3:
        sav_disp = f"{kpis['savings_rate']:.1f}%" if kpis["has_income"] else "0.0% (No Income)"
        render_kpi_card(
            "Savings Percentage",
            sav_disp,
            f"Net balance: {format_inr(kpis['net_balance'])}",
            c["accent_secondary"],
            "📈",
        )

    with c4:
        exp_diff = comparison["expense_diff"]
        exp_pct = comparison["expense_pct_change"]
        pct_text = f" ({exp_pct:+.1f}% vs {compare_month})" if exp_pct is not None else f" vs {compare_month}"
        render_kpi_card(
            "MoM Expense Change",
            f"{'+' if exp_diff > 0 else ''}{format_inr(exp_diff)}",
            f"Delta{pct_text}",
            c["warning"] if exp_diff > 0 else c["success"],
            "🔄",
        )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # Row 1: Monthly Spending Trends + Income vs Expense Comparison
    left, right = st.columns(2)
    with left:
        st.subheader("Monthly Spending Trends")
        fig_spend = go.Figure()
        fig_spend.add_trace(
            go.Scatter(
                x=trends_df["month"],
                y=trends_df["expense"],
                mode="lines+markers",
                name="Monthly Expense",
                fill="tozeroy",
                line=dict(color=c["accent_primary"], width=3),
                fillcolor="rgba(139, 124, 255, 0.16)",
                hovertemplate="Month: %{x}<br>Spent: ₹%{y:,.2f}<extra></extra>",
            )
        )
        fig_spend.add_hline(
            y=averages["avg_monthly_expense"],
            line_dash="dash",
            line_color=c["chart_amber"],
            annotation_text=f"Avg: {format_inr(averages['avg_monthly_expense'])}",
            annotation_position="top right",
            annotation_font_color=c["text_primary"],
        )
        fig_spend.update_layout(xaxis_title="Month", yaxis_title="Expenses (₹)")
        apply_plotly_theme(fig_spend, height=340)
        st.plotly_chart(fig_spend, use_container_width=True)

    with right:
        st.subheader("Income vs Expense Comparison")
        fig_ie = go.Figure()
        fig_ie.add_trace(
            go.Bar(
                x=trends_df["month"],
                y=trends_df["income"],
                name="Income",
                marker_color=c["chart_income"],
                hovertemplate="Month: %{x}<br>Income: ₹%{y:,.2f}<extra></extra>",
            )
        )
        fig_ie.add_trace(
            go.Bar(
                x=trends_df["month"],
                y=trends_df["expense"],
                name="Expenses",
                marker_color=c["chart_expense"],
                hovertemplate="Month: %{x}<br>Expenses: ₹%{y:,.2f}<extra></extra>",
            )
        )
        fig_ie.add_trace(
            go.Scatter(
                x=trends_df["month"],
                y=trends_df["net_balance"],
                mode="lines+markers",
                name="Net Balance",
                line=dict(color=c["accent_secondary"], width=2.5),
                hovertemplate="Month: %{x}<br>Net Balance: ₹%{y:,.2f}<extra></extra>",
            )
        )
        fig_ie.update_layout(barmode="group", xaxis_title="Month", yaxis_title="Amount (₹)")
        apply_plotly_theme(fig_ie, height=340)
        st.plotly_chart(fig_ie, use_container_width=True)

    # Row 2: Category-Wise Spending + Month-to-Month Comparison
    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader(f"Category-Wise Spending ({selected_month})")
        if cat_df.empty:
            st.info(f"No category expense data recorded for {selected_month}.")
        else:
            fig_cat = px.bar(
                cat_df.sort_values("total_amount", ascending=True),
                x="total_amount",
                y="category",
                orientation="h",
                text="share_pct",
                color="category",
                color_discrete_sequence=CHART_PALETTE,
            )
            fig_cat.update_traces(
                texttemplate="%{text:.1f}%",
                textposition="outside",
                textfont=dict(color=c["text_primary"], size=11),
                hovertemplate="<b>%{y}</b><br>Spent: ₹%{x:,.2f}<extra></extra>",
            )
            fig_cat.update_layout(showlegend=False, xaxis_title="Amount (₹)", yaxis_title="")
            apply_plotly_theme(fig_cat, height=340)
            st.plotly_chart(fig_cat, use_container_width=True)

    with c_right:
        st.subheader(f"Month-to-Month Comparison ({selected_month} vs {compare_month})")
        if cat_comparison_df.empty:
            st.info(f"No expense records in {selected_month} or {compare_month} to compare.")
        else:
            fig_cmp = go.Figure(
                data=[
                    go.Bar(
                        name=selected_month,
                        x=cat_comparison_df["category"],
                        y=cat_comparison_df["current_amount"],
                        marker_color=c["accent_primary"],
                        hovertemplate=f"<b>%{{x}}</b><br>{selected_month}: ₹%{{y:,.2f}}<extra></extra>",
                    ),
                    go.Bar(
                        name=compare_month,
                        x=cat_comparison_df["category"],
                        y=cat_comparison_df["previous_amount"],
                        marker_color=c["accent_secondary"],
                        hovertemplate=f"<b>%{{x}}</b><br>{compare_month}: ₹%{{y:,.2f}}<extra></extra>",
                    ),
                ]
            )
            fig_cmp.update_layout(barmode="group", xaxis_title="Category", yaxis_title="Amount (₹)")
            apply_plotly_theme(fig_cmp, height=340)
            st.plotly_chart(fig_cmp, use_container_width=True)

    # Row 3: Cumulative Daily Spend + Payment Method Breakdown
    d_left, d_right = st.columns(2)
    with d_left:
        st.subheader(f"Cumulative Daily Spending — {format_month_label(selected_month)}")
        if daily_df.empty:
            st.info(f"No expense entries recorded in {format_month_label(selected_month)}.")
        else:
            fig_daily = go.Figure()
            fig_daily.add_trace(
                go.Scatter(
                    x=daily_df["date"],
                    y=daily_df["cumulative_expense"],
                    mode="lines+markers",
                    name="Cumulative Spend",
                    fill="tozeroy",
                    line=dict(color=c["accent_secondary"], width=2.5),
                    fillcolor="rgba(54, 207, 201, 0.16)",
                    hovertemplate="Date: %{x}<br>Cumulative: ₹%{y:,.2f}<extra></extra>",
                )
            )
            fig_daily.update_layout(xaxis_title="Date", yaxis_title="Cumulative Spend (₹)")
            apply_plotly_theme(fig_daily, height=320)
            st.plotly_chart(fig_daily, use_container_width=True)

    with d_right:
        st.subheader(f"Payment Method Breakdown ({selected_month})")
        month_expenses = filter_transactions_by_month(all_txns, selected_month)
        month_expenses = month_expenses[month_expenses["type"] == "expense"]
        if month_expenses.empty:
            st.info("No payment method data for this month.")
        else:
            pm_df = (
                month_expenses.groupby("payment_method", as_index=False)["amount"]
                .sum()
                .sort_values("amount", ascending=False)
            )
            fig_pm = px.bar(
                pm_df,
                x="payment_method",
                y="amount",
                color="payment_method",
                color_discrete_sequence=CHART_PALETTE,
            )
            fig_pm.update_traces(hovertemplate="<b>%{x}</b><br>Spent: ₹%{y:,.2f}<extra></extra>")
            fig_pm.update_layout(showlegend=False, xaxis_title="Payment Method", yaxis_title="Amount (₹)")
            apply_plotly_theme(fig_pm, height=320)
            st.plotly_chart(fig_pm, use_container_width=True)

    # Month-by-Month Summary Table
    st.subheader("Month-by-Month Financial Summary")
    disp_trends = trends_df.sort_values("month", ascending=False).copy()
    disp_trends["Income"] = disp_trends["income"].apply(format_inr)
    disp_trends["Expenses"] = disp_trends["expense"].apply(format_inr)
    disp_trends["Net Balance"] = disp_trends["net_balance"].apply(format_inr)
    disp_trends["Savings Rate"] = disp_trends["savings_rate"].apply(lambda v: f"{v:.1f}%")
    st.dataframe(
        disp_trends[["month", "Income", "Expenses", "Net Balance", "Savings Rate"]].rename(columns={"month": "Month"}),
        use_container_width=True,
        hide_index=True,
    )
