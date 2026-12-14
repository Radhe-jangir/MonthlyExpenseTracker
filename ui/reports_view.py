"""
Module 5: Reports & Exports
Provides downloadable CSV exports (monthly or full ledger) and
formatted monthly PDF financial statements using ReportLab.
"""

import streamlit as st

from analytics import (
    calculate_budget_utilisation,
    calculate_expense_by_category,
    calculate_monthly_kpis,
    filter_transactions_by_month,
)
import config
from database import SpendWiseDB
from reports import generate_monthly_pdf_bytes
from ui.styles import render_page_header
from utils import dataframe_to_csv_bytes, format_inr, format_month_label


def render_reports(db: SpendWiseDB, selected_month: str) -> None:
    """Render CSV and PDF report download center."""
    render_page_header(
        f"Financial Reports — {format_month_label(selected_month)}",
        "Generate and download structured CSV datasets and monthly PDF financial statements.",
    )

    all_txns = db.get_transactions()
    budgets_df = db.get_budgets(month=selected_month)
    month_txns = filter_transactions_by_month(all_txns, selected_month)
    kpis = calculate_monthly_kpis(all_txns, selected_month)
    cat_df = calculate_expense_by_category(all_txns, month=selected_month)
    util_df = calculate_budget_utilisation(all_txns, budgets_df, month=selected_month)

    col_csv, col_pdf = st.columns(2)

    with col_csv:
        st.subheader("CSV Data Export")
        st.write("Export structured UTF-8 CSV files compatible with Excel, Google Sheets, and Pandas.")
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

    with col_pdf:
        st.subheader("Monthly PDF Report (ReportLab)")
        st.write(
            "Download a formatted A4 statement containing selected month, income & expenses, "
            "net balance, savings rate, category summary, and budget utilisation."
        )
        pdf_bytes = generate_monthly_pdf_bytes(all_txns, budgets_df, selected_month)
        st.download_button(
            label=f"Download {selected_month} Financial Report (PDF)",
            data=pdf_bytes,
            file_name=f"spendwise_report_{selected_month}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
        if st.button("Save PDF Copy to report/generated/", use_container_width=True):
            config.REPORT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            out_path = config.REPORT_OUTPUT_DIR / f"spendwise_report_{selected_month}.pdf"
            out_path.write_bytes(pdf_bytes)
            st.success(f"Saved PDF to `{out_path}`")

    st.divider()
    st.subheader(f"Statement Preview — {format_month_label(selected_month)}")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Income", format_inr(kpis["total_income"]))
    m2.metric("Total Expenses", format_inr(kpis["total_expenses"]))
    m3.metric("Net Balance", format_inr(kpis["net_balance"]))
    m4.metric("Savings Rate", f"{kpis['savings_rate']:.1f}%" if kpis["has_income"] else "N/A")

    p1, p2 = st.columns(2)
    with p1:
        st.markdown("**Category Summary**")
        if cat_df.empty:
            st.caption("No expenses for this month.")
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
        st.markdown("**Budget Utilisation Summary**")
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
