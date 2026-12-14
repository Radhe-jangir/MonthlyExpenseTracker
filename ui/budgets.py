"""
Module 3: Monthly Category Budgets
Manages monthly category budget limits, actual spending, remaining balance,
progress bars, Budget vs Actual chart, 80% warnings, and 100% exceeded alerts.
All figures are computed dynamically from SQLite transactions and budgets.
"""

from datetime import datetime
import html
import plotly.graph_objects as go
import streamlit as st

from analytics import calculate_budget_utilisation, calculate_expense_by_category
from config import COLORS
from database import SpendWiseDB
from ui.styles import apply_plotly_theme, render_kpi_card, render_page_header
from utils import ValidationError, format_inr, format_month_label


def _previous_month(month_str: str) -> str:
    dt = datetime.strptime(month_str, "%Y-%m")
    if dt.month == 1:
        return f"{dt.year - 1:04d}-12"
    return f"{dt.year:04d}-{dt.month - 1:02d}"


def render_budgets(db: SpendWiseDB, selected_month: str) -> None:
    """Render budget planning and threshold alert monitoring."""
    render_page_header(
        f"Budget Planner — {format_month_label(selected_month)}",
        "Create and update monthly category budgets with live actual spending, remaining balance, and 80% / 100% alerts.",
    )

    all_txns = db.get_transactions()
    budgets_df = db.get_budgets(month=selected_month)
    expense_cats_df = db.get_categories(txn_type="expense")
    expense_categories = expense_cats_df["name"].tolist() if not expense_cats_df.empty else []

    existing_budget_map = (
        dict(zip(budgets_df["category"], budgets_df["amount"]))
        if not budgets_df.empty
        else {}
    )

    # Set / Update Budget Form (pre-fills existing budget when category is selected)
    with st.expander("Create or Update Category Budget", expanded=budgets_df.empty):
        sel_col, info_col = st.columns([2, 2])
        with sel_col:
            b_category = st.selectbox(
                "Expense Category",
                options=expense_categories,
                key=f"budget_cat_select_{selected_month}",
            )
        current_limit = existing_budget_map.get(b_category)
        with info_col:
            st.markdown("<div style='height: 1.85rem;'></div>", unsafe_allow_html=True)
            if current_limit is not None:
                st.caption(f"Current limit for **{b_category}**: {format_inr(current_limit)} (saving will update it)")
            else:
                st.caption(f"No budget set yet for **{b_category}** in {selected_month}.")

        with st.form(f"upsert_budget_form_{selected_month}_{b_category}"):
            c2, c3 = st.columns([2, 1])
            with c2:
                default_amt = float(current_limit) if current_limit is not None else 3000.0
                b_amount = st.number_input(
                    "Monthly Budget Amount (₹)",
                    min_value=0.0,
                    value=default_amt,
                    step=250.0,
                    format="%.2f",
                )
            with c3:
                st.markdown("<div style='height: 1.7rem;'></div>", unsafe_allow_html=True)
                btn_label = "Update Budget" if current_limit is not None else "Create Budget"
                submitted = st.form_submit_button(btn_label, type="primary", use_container_width=True)

            if submitted:
                try:
                    db.upsert_budget(month=selected_month, category=b_category, amount=b_amount)
                    st.success(f"Budget saved for **{b_category}** in {selected_month}: {format_inr(b_amount)}.")
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))

        # Optional convenience: Copy budgets from previous month
        prev_month = _previous_month(selected_month)
        prev_budgets = db.get_budgets(month=prev_month)
        if not prev_budgets.empty:
            if st.button(f"Copy {len(prev_budgets)} Budget(s) from {format_month_label(prev_month)}", use_container_width=True):
                for _, pb in prev_budgets.iterrows():
                    db.upsert_budget(month=selected_month, category=str(pb["category"]), amount=float(pb["amount"]))
                st.success(f"Copied budgets from {prev_month} into {selected_month}.")
                st.rerun()

    util_df = calculate_budget_utilisation(all_txns, budgets_df, selected_month)
    if util_df.empty:
        st.markdown(
            f"""
            <div class="sw-empty-card">
                <div class="sw-empty-title">No Budgets Set for {html.escape(format_month_label(selected_month))}</div>
                <div class="sw-empty-desc">
                    Create a category budget above to track actual spending, remaining balance,
                    and automatic <b>80% Warning</b> / <b>100% Exceeded</b> alerts.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Top Alert Banners
    exceeded = util_df[util_df["status"] == "EXCEEDED"]
    warnings = util_df[util_df["status"] == "WARNING"]
    if not exceeded.empty:
        cats = ", ".join(f"{r['category']} ({r['utilisation_pct']:.1f}%)" for _, r in exceeded.iterrows())
        st.error(f"100%+ Budget Exceeded Warning: {cats}")
    if not warnings.empty:
        cats = ", ".join(f"{r['category']} ({r['utilisation_pct']:.1f}%)" for _, r in warnings.iterrows())
        st.warning(f"80%+ Budget Warning: {cats}")

    # KPI Summary Row
    total_budget = float(util_df["budget_amount"].sum())
    total_actual = float(util_df["actual_spent"].sum())
    total_remaining = round(total_budget - total_actual, 2)
    overall_pct = round((total_actual / total_budget) * 100.0, 1) if total_budget > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Total Budgeted", format_inr(total_budget), f"{len(util_df)} category limit(s)", COLORS["accent_primary"])
    with k2:
        render_kpi_card("Actual Spending", format_inr(total_actual), "Live from SQLite expenses", COLORS["accent_secondary"])
    with k3:
        rem_color = COLORS["success"] if total_remaining >= 0 else COLORS["danger"]
        render_kpi_card("Remaining Budget", format_inr(total_remaining), "Across budgeted categories", rem_color)
    with k4:
        pct_color = COLORS["danger"] if overall_pct >= 100 else COLORS["warning"] if overall_pct >= 80 else COLORS["accent_blue"]
        render_kpi_card("Percentage Utilised", f"{overall_pct:.1f}%", "Actual spent / total budget", pct_color)

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # Budget vs Actual Visual Comparison Chart
    st.subheader("Budget vs Actual Spending")
    fig_bva = go.Figure(
        data=[
            go.Bar(
                name="Budget Limit",
                x=util_df["category"],
                y=util_df["budget_amount"],
                marker_color=COLORS["accent_blue"],
                hovertemplate="<b>%{x}</b><br>Budget: ₹%{y:,.2f}<extra></extra>",
            ),
            go.Bar(
                name="Actual Spent",
                x=util_df["category"],
                y=util_df["actual_spent"],
                marker_color=[
                    COLORS["danger"] if s == "EXCEEDED" else COLORS["warning"] if s == "WARNING" else COLORS["accent_primary"]
                    for s in util_df["status"]
                ],
                hovertemplate="<b>%{x}</b><br>Actual: ₹%{y:,.2f}<extra></extra>",
            ),
        ]
    )
    fig_bva.update_layout(barmode="group", xaxis_title="Category", yaxis_title="Amount (₹)")
    apply_plotly_theme(fig_bva, height=300)
    st.plotly_chart(fig_bva, use_container_width=True)

    # Category Cards with Progress Bars & Threshold Badges
    st.subheader("Category Budget Breakdown")
    for _, row in util_df.iterrows():
        status = row["status"]
        pct = float(row["utilisation_pct"])
        bar_pct = min(max(pct, 0.0), 100.0)

        if status == "EXCEEDED":
            badge_cls = "sw-badge-danger"
            badge_text = "EXCEEDED (100%+)"
            bar_color = COLORS["danger"]
        elif status == "WARNING":
            badge_cls = "sw-badge-warn"
            badge_text = "WARNING (80%+)"
            bar_color = COLORS["warning"]
        else:
            badge_cls = "sw-badge-ok"
            badge_text = "ON TRACK"
            bar_color = COLORS["success"]

        rem_val = float(row["remaining_budget"])
        rem_label = (
            f"Remaining: {format_inr(rem_val)}"
            if rem_val >= 0
            else f"Overspent: -{format_inr(abs(rem_val))}"
        )

        col_card, col_del = st.columns([6, 1])
        with col_card:
            st.markdown(
                f"""
                <div class="sw-panel">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.45rem;">
                        <span style="font-weight:600; font-size:1rem; color:{COLORS['text_primary']};">
                            {html.escape(str(row['category']))}
                        </span>
                        <span class="sw-badge {badge_cls}">{badge_text} &bull; {pct:.1f}% Utilised</span>
                    </div>
                    <div style="background-color:#0B1120; border-radius:999px; height:9px; overflow:hidden; margin-bottom:0.55rem;">
                        <div style="width:{bar_pct:.1f}%; background-color:{bar_color}; height:100%; border-radius:999px;"></div>
                    </div>
                    <div style="display:flex; flex-wrap:wrap; justify-content:space-between; gap:0.5rem; font-size:0.84rem; color:{COLORS['text_secondary']};">
                        <span>Budget: <b style="color:{COLORS['text_primary']};">{format_inr(row['budget_amount'])}</b></span>
                        <span>Actual Spending: <b style="color:{COLORS['text_primary']};">{format_inr(row['actual_spent'])}</b></span>
                        <span><b style="color:{COLORS['text_primary']};">{html.escape(rem_label)}</b></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_del:
            st.markdown("<div style='height: 1.6rem;'></div>", unsafe_allow_html=True)
            if st.button("Remove", key=f"del_budget_{int(row['id'])}", use_container_width=True):
                db.delete_budget(int(row["id"]))
                st.rerun()

    # Unbudgeted Expenses Hint (if any category has spending without a budget)
    cat_expenses = calculate_expense_by_category(all_txns, month=selected_month)
    if not cat_expenses.empty:
        budgeted_set = set(util_df["category"].tolist())
        unbudgeted = cat_expenses[~cat_expenses["category"].isin(budgeted_set)]
        if not unbudgeted.empty:
            summary = ", ".join(
                f"{r['category']} ({format_inr(r['total_amount'])})" for _, r in unbudgeted.iterrows()
            )
            st.info(f"Unbudgeted expense categories in {selected_month}: {summary}")
