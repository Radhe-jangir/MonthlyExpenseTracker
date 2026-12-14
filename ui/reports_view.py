"""
Module 5: Reports Page
Provides monthly financial summary, category-wise breakdown, monthly comparisons,
and functional CSV & ReportLab PDF exports from actual SQLite data.
"""

import streamlit as st

from analytics import (
    calculate_budget_utilisation,
    calculate_expense_by_category,
    calculate_monthly_kpis,
    calculate_monthly_trends,
    filter_transactions_by_month,
)
from database import SpendWiseDB
from reports import generate_monthly_pdf_bytes
from ui.styles import get_active_palette, render_kpi_card, render_page_header
from utils import dataframe_to_csv_bytes, format_inr, format_month_label


def render_reports(db: SpendWiseDB, selected_month: str) -> None:
    """Render monthly financial summary, comparisons, and CSV/PDF export center."""
    c = get_active_palette()
    render_page_header(
        f"Reports — {format_month_label(selected_month)}",
        "Review monthly statements, category breakdowns, comparisons, and download CSV or PDF reports.",
    )

    all_txns = db.get_transactions()
    budgets_df = db.get_budgets(month=selected_month)
    month_txns = filter_transactions_by_month(all_txns, selected_month)
    kpis = calculate_monthly_kpis(all_txns, selected_month)
    cat_df = calculate_expense_by_category(all_txns, month=selected_month)
    util_df = calculate_budget_utilisation(all_txns, budgets_df, month=selected_month)
    trends_df = calculate_monthly_trends(all_txns)

    # Monthly Financial Summary Cards
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_kpi_card("Total Income", format_inr(kpis["total_income"]), f"{kpis['income_count']} entry(s)", c["success"], "💰")
    with m2:
        render_kpi_card("Total Expenses", format_inr(kpis["total_expenses"]), f"{kpis['expense_count']} entry(s)", c["danger"], "💸")
    with m3:
        bal_accent = c["accent_primary"] if kpis["net_balance"] >= 0 else c["danger"]
        render_kpi_card("Net Savings", format_inr(kpis["net_balance"]), "Income minus expenses", bal_accent, "🏦")
    with m4:
        rate_str = f"{kpis['savings_rate']:.1f}%" if kpis["has_income"] else "N/A"
        render_kpi_card("Savings Rate", rate_str, "Selected month ratio", c["accent_secondary"], "📈")

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # Export Buttons Row
    col_pdf, col_csv = st.columns(2)

    with col_pdf:
        st.subheader("PDF Statement (ReportLab)")
        with st.spinner("Preparing monthly PDF statement..."):
            pdf_bytes = generate_monthly_pdf_bytes(all_txns, budgets_df, selected_month)
        st.download_button(
            label=f"Download {selected_month} Financial Report (PDF)",
            data=pdf_bytes,
            file_name=f"spendwise_report_{selected_month}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )

    with col_csv:
        st.subheader("CSV Data Exports")
        month_csv_bytes = dataframe_to_csv_bytes(month_txns)
        st.download_button(
            label=f"Download {selected_month} Transactions (CSV)",
            data=month_csv_bytes,
            file_name=f"spendwise_transactions_{selected_month}.csv",
            mime="text/csv",
            use_container_width=True,
            disabled=month_txns.empty,
        )

        all_csv_bytes = dataframe_to_csv_bytes(all_txns)
        st.download_button(
            label="Download Complete Ledger (CSV)",
            data=all_csv_bytes,
            file_name="spendwise_all_transactions.csv",
            mime="text/csv",
            use_container_width=True,
            disabled=all_txns.empty,
        )

        budget_csv_bytes = dataframe_to_csv_bytes(util_df)
        st.download_button(
            label=f"Download {selected_month} Budget Summary (CSV)",
            data=budget_csv_bytes,
            file_name=f"spendwise_budgets_{selected_month}.csv",
            mime="text/csv",
            use_container_width=True,
            disabled=util_df.empty,
        )

        if all_txns.empty and util_df.empty:
            st.caption("Add transactions or budgets to enable CSV downloads.")

    st.divider()

    # Category Breakdown + Budget Summary
    p1, p2 = st.columns(2)
    with p1:
        st.subheader("Category-Wise Breakdown")
        if cat_df.empty:
            st.caption("No expenses recorded for this month.")
        else:
            c_disp = cat_df.copy()
            c_disp["total_amount"] = c_disp["total_amount"].apply(format_inr)
            c_disp["share_pct"] = c_disp["share_pct"].apply(lambda v: f"{v:.1f}%")
            st.dataframe(
                c_disp.rename(
                    columns={
                        "category": "Category",
                        "total_amount": "Amount",
                        "txn_count": "Txns",
                        "share_pct": "Share",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    with p2:
        st.subheader("Budget Utilisation Summary")
        if util_df.empty:
            st.caption("No budgets set for this month.")
        else:
            u_disp = util_df.copy()
            u_disp["budget_amount"] = u_disp["budget_amount"].apply(format_inr)
            u_disp["actual_spent"] = u_disp["actual_spent"].apply(format_inr)
            u_disp["utilisation_pct"] = u_disp["utilisation_pct"].apply(lambda v: f"{v:.1f}%")
            st.dataframe(
                u_disp[["category", "budget_amount", "actual_spent", "utilisation_pct", "status"]].rename(
                    columns={
                        "category": "Category",
                        "budget_amount": "Budget",
                        "actual_spent": "Spent",
                        "utilisation_pct": "Used",
                        "status": "Status",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    # Monthly Comparisons Table
    st.subheader("Monthly Comparisons")
    if trends_df.empty:
        st.caption("Record transactions across months to compare monthly performance.")
    else:
        comp_disp = trends_df.sort_values("month", ascending=False).copy()
        comp_disp["Income"] = comp_disp["income"].apply(format_inr)
        comp_disp["Expenses"] = comp_disp["expense"].apply(format_inr)
        comp_disp["Net Savings"] = comp_disp["net_balance"].apply(format_inr)
        comp_disp["Savings Rate"] = comp_disp["savings_rate"].apply(lambda v: f"{v:.1f}%")
        st.dataframe(
            comp_disp[["month", "Income", "Expenses", "Net Savings", "Savings Rate"]].rename(columns={"month": "Month"}),
            use_container_width=True,
            hide_index=True,
        )
