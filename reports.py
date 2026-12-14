"""
PDF and CSV Report Generation for SpendWise.
Uses ReportLab to produce clean, structured monthly financial statements.
"""

from datetime import datetime
import io
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from analytics import (
    calculate_budget_utilisation,
    calculate_expense_by_category,
    calculate_monthly_kpis,
    filter_transactions_by_month,
)
from config import APP_DISCLAIMER, APP_NAME
from utils import format_inr, format_month_label


def _pdf_money(amount: float) -> str:
    """Format INR amount using ASCII-safe 'INR ' prefix for standard PDF fonts."""
    formatted = format_inr(amount)
    return formatted.replace("₹", "INR ")


def _truncate_text(value: str | None, max_len: int = 32) -> str:
    """Trim long table cell strings so columns never overflow."""
    text = str(value or "-")
    if len(text) > max_len:
        return text[: max_len - 3] + "..."
    return text


def generate_monthly_pdf_bytes(
    transactions_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    month: str,
) -> bytes:
    """
    Build a monthly financial PDF report in memory and return raw PDF bytes.
    Handles empty transaction and empty budget states gracefully.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"{APP_NAME} Monthly Report - {month}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SpendWiseTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "SpendWiseSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "SpendWiseSection",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#312E81"),
        spaceBefore=10,
        spaceAfter=6,
    )
    note_style = ParagraphStyle(
        "SpendWiseNote",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#64748B"),
    )

    kpis = calculate_monthly_kpis(transactions_df, month)
    cat_df = calculate_expense_by_category(transactions_df, month=month)
    budget_df = calculate_budget_utilisation(transactions_df, budgets_df, month=month)
    month_txns = filter_transactions_by_month(transactions_df, month)

    elements = []
    elements.append(Paragraph(f"{APP_NAME} — Monthly Financial Statement", title_style))
    elements.append(
        Paragraph(
            f"Reporting Period: <b>{format_month_label(month)} ({month})</b> &nbsp;|&nbsp; "
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            subtitle_style,
        )
    )
    elements.append(Paragraph(APP_DISCLAIMER, note_style))
    elements.append(Spacer(1, 8))

    # 1. Executive KPI Summary
    elements.append(Paragraph("1. Monthly Financial Summary", section_style))
    savings_display = f"{kpis['savings_rate']:.2f}%" if kpis["has_income"] else "N/A (Zero Income)"
    kpi_table_data = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Total Income",
            _pdf_money(kpis["total_income"]),
            "Total Expenses",
            _pdf_money(kpis["total_expenses"]),
        ],
        [
            "Net Balance",
            _pdf_money(kpis["net_balance"]),
            "Savings Rate",
            savings_display,
        ],
        [
            "Income Entries",
            str(kpis["income_count"]),
            "Expense Entries",
            str(kpis["expense_count"]),
        ],
    ]
    kpi_table = Table(kpi_table_data, colWidths=[40 * mm, 48 * mm, 40 * mm, 48 * mm])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E1B4B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 8))

    # 2. Category Expense Breakdown
    elements.append(Paragraph("2. Expense Breakdown by Category", section_style))
    if cat_df.empty:
        elements.append(Paragraph("No expense transactions recorded for this month.", styles["Normal"]))
    else:
        cat_rows = [["Category", "Transactions", "Amount Spent", "Share (%)"]]
        for _, r in cat_df.iterrows():
            cat_rows.append(
                [
                    _truncate_text(r["category"], 34),
                    str(int(r["txn_count"])),
                    _pdf_money(float(r["total_amount"])),
                    f"{float(r['share_pct']):.2f}%",
                ]
            )
        cat_table = Table(cat_rows, colWidths=[66 * mm, 30 * mm, 46 * mm, 34 * mm])
        cat_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312E81")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(cat_table)
    elements.append(Spacer(1, 8))

    # 3. Budget Utilisation Summary
    elements.append(Paragraph("3. Monthly Budget Utilisation", section_style))
    if budget_df.empty:
        elements.append(Paragraph("No category budgets configured for this month.", styles["Normal"]))
    else:
        b_rows = [["Category", "Budget", "Actual", "Remaining", "Used (%)", "Status"]]
        for _, r in budget_df.iterrows():
            b_rows.append(
                [
                    _truncate_text(r["category"], 24),
                    _pdf_money(float(r["budget_amount"])),
                    _pdf_money(float(r["actual_spent"])),
                    _pdf_money(float(r["remaining_budget"])),
                    f"{float(r['utilisation_pct']):.1f}%",
                    str(r["status"]),
                ]
            )
        b_table = Table(b_rows, colWidths=[44 * mm, 30 * mm, 30 * mm, 30 * mm, 20 * mm, 22 * mm])
        b_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312E81")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ALIGN", (1, 1), (4, -1), "RIGHT"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(b_table)
    elements.append(Spacer(1, 8))

    # 4. Transaction Ledger
    elements.append(Paragraph("4. Transaction Ledger", section_style))
    if month_txns.empty:
        elements.append(Paragraph("No transactions recorded for this month.", styles["Normal"]))
    else:
        t_rows = [["Date", "Type", "Category", "Method", "Amount", "Description"]]
        for _, r in month_txns.sort_values(by=["date", "id"], ascending=[False, False]).iterrows():
            t_rows.append(
                [
                    str(r["date"]),
                    str(r["type"]).capitalize(),
                    _truncate_text(r["category"], 20),
                    _truncate_text(r["payment_method"], 14),
                    _pdf_money(float(r["amount"])),
                    _truncate_text(r["description"], 36),
                ]
            )
        t_table = Table(t_rows, colWidths=[23 * mm, 17 * mm, 34 * mm, 24 * mm, 28 * mm, 50 * mm])
        t_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E1B4B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                    ("ALIGN", (4, 1), (4, -1), "RIGHT"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(t_table)

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
