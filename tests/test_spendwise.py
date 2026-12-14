"""
Automated Test Suite for SpendWise.
Tests database initialization, CRUD operations, business formulas,
budget threshold alerts, edge cases (empty DB, zero income, invalid inputs),
and CSV/PDF report exports.
"""

import base64
from datetime import date, timedelta
from pathlib import Path
import re
import sqlite3
import sys
import zlib

import pandas as pd
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from analytics import (
    calculate_budget_utilisation,
    calculate_category_month_comparison,
    calculate_daily_expense_trend,
    calculate_expense_averages,
    calculate_expense_by_category,
    calculate_goals_progress,
    calculate_month_comparison,
    calculate_monthly_kpis,
    calculate_monthly_trends,
    get_highest_spending_category,
)
from database import SpendWiseDB
from reports import generate_monthly_pdf_bytes
from utils import ValidationError, dataframe_to_csv_bytes, format_inr


@pytest.fixture
def temp_db(tmp_path: Path) -> SpendWiseDB:
    """Create a fresh isolated SQLite database for each test."""
    return SpendWiseDB(db_path=tmp_path / "test_spendwise.db")


def test_database_auto_initialisation(temp_db: SpendWiseDB) -> None:
    assert temp_db.db_path.exists()
    cats = temp_db.get_categories()
    assert not cats.empty
    assert "Food & Dining" in cats["name"].values
    assert "Salary / Stipend" in cats["name"].values


def test_empty_database_state(temp_db: SpendWiseDB) -> None:
    txns = temp_db.get_transactions()
    budgets = temp_db.get_budgets(month="2026-12")
    goals = temp_db.get_savings_goals()

    assert txns.empty
    assert budgets.empty
    assert goals.empty

    kpis = calculate_monthly_kpis(txns, "2026-12")
    assert kpis["total_income"] == 0.0
    assert kpis["total_expenses"] == 0.0
    assert kpis["net_balance"] == 0.0
    assert kpis["savings_rate"] == 0.0
    assert kpis["has_income"] is False

    assert calculate_expense_by_category(txns, "2026-12").empty
    assert calculate_monthly_trends(txns).empty
    assert calculate_budget_utilisation(txns, budgets, "2026-12").empty
    assert calculate_goals_progress(goals).empty
    assert get_highest_spending_category(txns, "2026-12") is None

    pdf_bytes = generate_monthly_pdf_bytes(txns, budgets, "2026-12")
    assert pdf_bytes.startswith(b"%PDF-")


def test_add_edit_delete_transaction_updates_kpis(temp_db: SpendWiseDB) -> None:
    # Add income and expense in December 2026
    inc_id = temp_db.add_transaction("2026-12-01", "income", "Salary / Stipend", 40000, "Bank Transfer", "Stipend")
    exp_id = temp_db.add_transaction("2026-12-05", "expense", "Food & Dining", 5000, "UPI", "Lunch")

    df = temp_db.get_transactions()
    kpis = calculate_monthly_kpis(df, "2026-12")
    assert kpis["total_income"] == 40000.0
    assert kpis["total_expenses"] == 5000.0
    assert kpis["net_balance"] == 35000.0
    assert kpis["savings_rate"] == 87.5
    assert kpis["has_income"] is True

    # Edit expense amount -> KPIs must reflect updated amount
    updated = temp_db.update_transaction(
        txn_id=exp_id,
        txn_date="2026-12-05",
        txn_type="expense",
        category="Food & Dining",
        amount=10000,
        payment_method="UPI",
        description="Updated catering",
    )
    assert updated is True
    df_after_edit = temp_db.get_transactions()
    kpis_after_edit = calculate_monthly_kpis(df_after_edit, "2026-12")
    assert kpis_after_edit["total_expenses"] == 10000.0
    assert kpis_after_edit["net_balance"] == 30000.0
    assert kpis_after_edit["savings_rate"] == 75.0

    # Delete expense -> KPIs must update back
    deleted = temp_db.delete_transaction(exp_id)
    assert deleted is True
    df_after_del = temp_db.get_transactions()
    kpis_after_del = calculate_monthly_kpis(df_after_del, "2026-12")
    assert kpis_after_del["total_expenses"] == 0.0
    assert kpis_after_del["net_balance"] == 40000.0
    assert kpis_after_del["savings_rate"] == 100.0
    assert temp_db.get_transaction_by_id(inc_id) is not None


def test_zero_income_and_income_not_counted_as_expense(temp_db: SpendWiseDB) -> None:
    temp_db.add_transaction("2026-11-02", "expense", "Groceries", 2500, "UPI", "Groceries")
    df = temp_db.get_transactions()
    kpis = calculate_monthly_kpis(df, "2026-11")
    assert kpis["total_income"] == 0.0
    assert kpis["total_expenses"] == 2500.0
    assert kpis["net_balance"] == -2500.0
    assert kpis["savings_rate"] == 0.0
    assert kpis["has_income"] is False

    # Add income in same category name edge test or income category -> must NOT enter expense breakdown
    temp_db.add_transaction("2026-11-03", "income", "Salary / Stipend", 20000, "Bank Transfer", "Income")
    cat_df = calculate_expense_by_category(temp_db.get_transactions(), month="2026-11")
    assert list(cat_df["category"]) == ["Groceries"]
    assert float(cat_df.iloc[0]["total_amount"]) == 2500.0


def test_month_filtering_and_comparison(temp_db: SpendWiseDB) -> None:
    temp_db.add_transaction("2026-11-10", "income", "Salary / Stipend", 30000, "Bank Transfer", "Nov Salary")
    temp_db.add_transaction("2026-11-12", "expense", "Rent & Housing", 10000, "UPI", "Nov Rent")
    temp_db.add_transaction("2026-12-10", "income", "Salary / Stipend", 36000, "Bank Transfer", "Dec Salary")
    temp_db.add_transaction("2026-12-12", "expense", "Rent & Housing", 12000, "UPI", "Dec Rent")

    df = temp_db.get_transactions()
    comp = calculate_month_comparison(df, current_month="2026-12")
    assert comp["previous_month"] == "2026-11"
    assert comp["income_diff"] == 6000.0
    assert comp["expense_diff"] == 2000.0
    assert comp["income_pct_change"] == 20.0
    assert comp["expense_pct_change"] == 20.0


def test_budget_alerts_80_and_100_percent(temp_db: SpendWiseDB) -> None:
    month = "2026-12"
    temp_db.upsert_budget(month, "Transport & Fuel", 1000)   # 50% -> OK
    temp_db.upsert_budget(month, "Groceries", 1000)          # 85% -> WARNING
    temp_db.upsert_budget(month, "Food & Dining", 1000)      # 120% -> EXCEEDED

    temp_db.add_transaction("2026-12-03", "expense", "Transport & Fuel", 500, "UPI", "Metro")
    temp_db.add_transaction("2026-12-04", "expense", "Groceries", 850, "UPI", "Ration")
    temp_db.add_transaction("2026-12-05", "expense", "Food & Dining", 1200, "UPI", "Cafe")
    # Income in same month should never inflate expense budget utilisation
    temp_db.add_transaction("2026-12-01", "income", "Food & Dining", 5000, "UPI", "Refund test")

    util_df = calculate_budget_utilisation(
        temp_db.get_transactions(),
        temp_db.get_budgets(month=month),
        month=month,
    )
    status_map = dict(zip(util_df["category"], util_df["status"]))
    pct_map = dict(zip(util_df["category"], util_df["utilisation_pct"]))
    rem_map = dict(zip(util_df["category"], util_df["remaining_budget"]))

    assert status_map["Transport & Fuel"] == "OK"
    assert pct_map["Transport & Fuel"] == 50.0
    assert rem_map["Transport & Fuel"] == 500.0

    assert status_map["Groceries"] == "WARNING"
    assert pct_map["Groceries"] == 85.0
    assert rem_map["Groceries"] == 150.0

    assert status_map["Food & Dining"] == "EXCEEDED"
    assert pct_map["Food & Dining"] == 120.0
    assert rem_map["Food & Dining"] == -200.0


def test_budget_updates_when_transactions_edited_or_deleted(temp_db: SpendWiseDB) -> None:
    month = "2026-12"
    temp_db.upsert_budget(month, "Food & Dining", 1000)
    temp_db.upsert_budget(month, "Groceries", 1000)

    # Exact 80.0% boundary -> WARNING
    txn_id = temp_db.add_transaction("2026-12-05", "expense", "Food & Dining", 800, "UPI", "Meal prep")
    util = calculate_budget_utilisation(temp_db.get_transactions(), temp_db.get_budgets(month), month)
    row_food = util[util["category"] == "Food & Dining"].iloc[0]
    assert float(row_food["actual_spent"]) == 800.0
    assert float(row_food["remaining_budget"]) == 200.0
    assert float(row_food["utilisation_pct"]) == 80.0
    assert row_food["status"] == "WARNING"

    # Edit transaction amount to exact 100.0% -> EXCEEDED
    temp_db.update_transaction(txn_id, "2026-12-05", "expense", "Food & Dining", 1000, "UPI", "Meal prep updated")
    util = calculate_budget_utilisation(temp_db.get_transactions(), temp_db.get_budgets(month), month)
    row_food = util[util["category"] == "Food & Dining"].iloc[0]
    assert float(row_food["actual_spent"]) == 1000.0
    assert float(row_food["remaining_budget"]) == 0.0
    assert float(row_food["utilisation_pct"]) == 100.0
    assert row_food["status"] == "EXCEEDED"

    # Edit transaction category to Groceries and amount to 799.90 -> Food resets to 0%, Groceries becomes 79.99% OK
    temp_db.update_transaction(txn_id, "2026-12-05", "expense", "Groceries", 799.90, "UPI", "Moved to groceries")
    util = calculate_budget_utilisation(temp_db.get_transactions(), temp_db.get_budgets(month), month)
    food_after = util[util["category"] == "Food & Dining"].iloc[0]
    groc_after = util[util["category"] == "Groceries"].iloc[0]
    assert float(food_after["actual_spent"]) == 0.0
    assert float(food_after["remaining_budget"]) == 1000.0
    assert food_after["status"] == "OK"
    assert float(groc_after["actual_spent"]) == 799.90
    assert float(groc_after["utilisation_pct"]) == 79.99
    assert groc_after["status"] == "OK"

    # Delete transaction -> Groceries resets to 0% OK
    assert temp_db.delete_transaction(txn_id) is True
    util = calculate_budget_utilisation(temp_db.get_transactions(), temp_db.get_budgets(month), month)
    groc_deleted = util[util["category"] == "Groceries"].iloc[0]
    assert float(groc_deleted["actual_spent"]) == 0.0
    assert float(groc_deleted["remaining_budget"]) == 1000.0
    assert float(groc_deleted["utilisation_pct"]) == 0.0
    assert groc_deleted["status"] == "OK"


def test_validation_rejects_invalid_inputs(temp_db: SpendWiseDB) -> None:
    # Zero or negative amounts
    with pytest.raises(ValidationError):
        temp_db.add_transaction("2026-12-01", "expense", "Food & Dining", 0, "UPI", "Zero")
    with pytest.raises(ValidationError):
        temp_db.add_transaction("2026-12-01", "expense", "Food & Dining", -250, "UPI", "Negative")

    # Invalid date
    with pytest.raises(ValidationError):
        temp_db.add_transaction("2026-02-30", "expense", "Food & Dining", 100, "UPI", "Bad date")

    # Missing category or payment method
    with pytest.raises(ValidationError):
        temp_db.add_transaction("2026-12-01", "expense", "", 100, "UPI", "Missing cat")
    with pytest.raises(ValidationError):
        temp_db.add_transaction("2026-12-01", "expense", "Food & Dining", 100, "", "Missing method")

    # Invalid budget amount and month
    with pytest.raises(ValidationError):
        temp_db.upsert_budget("2026-13", "Food & Dining", 1000)
    with pytest.raises(ValidationError):
        temp_db.upsert_budget("2026-12", "Food & Dining", -10)

    # DB-level CHECK constraint verification
    with sqlite3.connect(temp_db.db_path) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO transactions (date, type, category, amount, payment_method) VALUES (?, ?, ?, ?, ?)",
                ("2026-12-01", "expense", "Food & Dining", -50.0, "UPI"),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO transactions (date, type, category, amount, payment_method) VALUES (?, ?, ?, ?, ?)",
                ("12-01-2026", "expense", "Food & Dining", 50.0, "UPI"),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO budgets (month, category, amount) VALUES (?, ?, ?)",
                ("2026/12", "Food & Dining", 500.0),
            )

    # Infinity, boolean, invalid ID, and invalid filter rejections
    with pytest.raises(ValidationError):
        temp_db.add_transaction("2026-12-01", "expense", "Food & Dining", float("inf"), "UPI", "Inf")
    with pytest.raises(ValidationError):
        temp_db.add_transaction("2026-12-01", "expense", "Food & Dining", True, "UPI", "Bool")
    with pytest.raises(ValidationError):
        temp_db.update_transaction(0, "2026-12-01", "expense", "Food & Dining", 100, "UPI", "Zero ID")
    with pytest.raises(ValidationError):
        temp_db.delete_transaction(-5)
    with pytest.raises(ValidationError):
        temp_db.get_transactions(txn_type="transfer")
    with pytest.raises(ValidationError):
        temp_db.get_categories(txn_type="unknown")


def test_category_crud_and_filtering(temp_db: SpendWiseDB) -> None:
    exp_cats = temp_db.get_categories(txn_type="expense")
    inc_cats = temp_db.get_categories(txn_type="income")
    assert all(exp_cats["type"] == "expense")
    assert all(inc_cats["type"] == "income")

    new_cat_id = temp_db.add_category("Subscriptions", "expense", "#0EA5E9")
    assert new_cat_id > 0
    updated_exp = temp_db.get_categories(txn_type="expense")
    assert "Subscriptions" in updated_exp["name"].values

    with pytest.raises(sqlite3.IntegrityError):
        temp_db.add_category("Subscriptions", "expense", "#0EA5E9")


def test_transactions_filters_monthly_and_missing_id(temp_db: SpendWiseDB) -> None:
    temp_db.add_transaction("2026-10-15", "expense", "Groceries", 1200, "Cash", "Oct Ration")
    temp_db.add_transaction("2026-12-02", "income", "Salary / Stipend", 35000, "Bank Transfer", "Dec Salary")
    temp_db.add_transaction("2026-12-04", "expense", "Food & Dining", 450, "UPI", "Dinner at hostel")
    temp_db.add_transaction("2026-12-06", "expense", "Groceries", 950, "Debit Card", "Supermarket")

    assert temp_db.get_available_months() == ["2026-12", "2026-10"]

    # Monthly filtering
    dec_all = temp_db.get_transactions(month="2026-12")
    assert len(dec_all) == 3
    oct_all = temp_db.get_transactions(month="2026-10")
    assert len(oct_all) == 1

    # Combined filters: month + type + category + payment_method
    filtered = temp_db.get_transactions(
        month="2026-12",
        txn_type="expense",
        category="Groceries",
        payment_method="Debit Card",
    )
    assert len(filtered) == 1
    assert float(filtered.iloc[0]["amount"]) == 950.0

    # Parameterized SQL injection safety check in search_query
    inj = temp_db.get_transactions(search_query="'; DROP TABLE transactions; --")
    assert inj.empty
    assert len(temp_db.get_transactions()) == 4

    # Non-existent ID update / delete / fetch
    assert temp_db.get_transaction_by_id(99999) is None
    assert temp_db.update_transaction(99999, "2026-12-01", "expense", "Groceries", 100, "UPI", "Ghost") is False
    assert temp_db.delete_transaction(99999) is False


def test_budget_crud_lifecycle(temp_db: SpendWiseDB) -> None:
    b1_id = temp_db.upsert_budget("2026-12", "Groceries", 3000)
    assert b1_id > 0
    b2_id = temp_db.upsert_budget("2026-11", "Groceries", 2500)
    assert b2_id > 0

    # Upsert on same (month, category) updates amount in place instead of inserting duplicate
    b1_updated_id = temp_db.upsert_budget("2026-12", "Groceries", 3500)
    assert b1_updated_id == b1_id

    dec_budgets = temp_db.get_budgets(month="2026-12")
    assert len(dec_budgets) == 1
    assert float(dec_budgets.iloc[0]["amount"]) == 3500.0

    all_budgets = temp_db.get_budgets()
    assert len(all_budgets) == 2

    assert temp_db.delete_budget(b1_id) is True
    assert temp_db.delete_budget(b1_id) is False
    assert temp_db.get_budgets(month="2026-12").empty


def test_savings_goals_crud_lifecycle(temp_db: SpendWiseDB) -> None:
    g_id = temp_db.add_savings_goal("Emergency Fund", 50000, 10000, "2027-06-30", "Initial reserve")
    assert g_id > 0

    goals = temp_db.get_savings_goals()
    assert len(goals) == 1
    assert goals.iloc[0]["name"] == "Emergency Fund"
    assert float(goals.iloc[0]["current_amount"]) == 10000.0

    with pytest.raises(sqlite3.IntegrityError):
        temp_db.add_savings_goal("Emergency Fund", 20000, 0, "2027-07-01")

    updated = temp_db.update_savings_goal(g_id, "Emergency Fund", 50000, 27500, "2027-08-31", "Top-up added")
    assert updated is True
    goals_after = temp_db.get_savings_goals()
    assert float(goals_after.iloc[0]["current_amount"]) == 27500.0
    assert goals_after.iloc[0]["deadline"] == "2027-08-31"

    assert temp_db.update_savings_goal(99999, "Ghost", 1000, 0, "2027-01-01") is False
    assert temp_db.delete_savings_goal(g_id) is True
    assert temp_db.delete_savings_goal(g_id) is False
    assert temp_db.get_savings_goals().empty


def test_sample_seeder_and_exports(temp_db: SpendWiseDB) -> None:
    ref = date(2026, 12, 13)
    counts = temp_db.seed_sample_data(reference_date=ref, replace_existing=True)
    assert counts["transactions"] > 0
    assert counts["budgets"] > 0
    assert counts["goals"] > 0

    txns = temp_db.get_transactions()
    budgets = temp_db.get_budgets(month="2026-12")
    goals = temp_db.get_savings_goals()

    # Search filter check
    filtered = temp_db.get_transactions(month="2026-12", search_query="Rent")
    assert not filtered.empty

    # CSV export
    csv_bytes = dataframe_to_csv_bytes(txns)
    assert b"category" in csv_bytes
    assert b"[Sample]" in csv_bytes

    # PDF export
    pdf_bytes = generate_monthly_pdf_bytes(txns, budgets, "2026-12")
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1500

    # Goals progress
    g_prog = calculate_goals_progress(goals, reference_date=ref)
    assert not g_prog.empty
    assert (g_prog["progress_pct"] >= 0).all()

    # Clear data
    temp_db.clear_all_data()
    assert temp_db.has_any_data() is False


def test_inr_formatting() -> None:
    assert format_inr(123456.5) == "₹1,23,456.50"
    assert format_inr(-500) == "-₹500.00"
    assert format_inr(None) == "₹0.00"


def test_analytics_averages_trends_and_category_comparison(temp_db: SpendWiseDB) -> None:
    # Empty state check
    empty_avg = calculate_expense_averages(temp_db.get_transactions(), month="2026-12")
    assert empty_avg["avg_monthly_expense"] == 0.0
    assert empty_avg["avg_transaction_expense"] == 0.0
    assert calculate_category_month_comparison(temp_db.get_transactions(), "2026-12", "2026-11").empty

    # Populate actual multi-month records in SQLite
    temp_db.add_transaction("2026-11-01", "income", "Salary / Stipend", 30000, "Bank Transfer", "Nov salary")
    temp_db.add_transaction("2026-11-05", "expense", "Food & Dining", 2000, "UPI", "Nov food")
    temp_db.add_transaction("2026-11-10", "expense", "Groceries", 1000, "UPI", "Nov groc")

    temp_db.add_transaction("2026-12-01", "income", "Salary / Stipend", 35000, "Bank Transfer", "Dec salary")
    temp_db.add_transaction("2026-12-04", "expense", "Food & Dining", 3000, "UPI", "Dec food 1")
    temp_db.add_transaction("2026-12-04", "expense", "Groceries", 1500, "UPI", "Dec groc")
    temp_db.add_transaction("2026-12-08", "expense", "Transport & Fuel", 1500, "UPI", "Dec commute")

    txns = temp_db.get_transactions()

    # Monthly trends: Nov=3000 exp, Dec=6000 exp
    trends = calculate_monthly_trends(txns)
    assert list(trends["month"]) == ["2026-11", "2026-12"]
    assert list(trends["expense"]) == [3000.0, 6000.0]

    # Averages: avg_monthly=(3000+6000)/2 = 4500.0; Dec avg_txn=(3000+1500+1500)/3 = 2000.0; Dec 2 spending days -> avg_daily=3000.0
    avg = calculate_expense_averages(txns, month="2026-12")
    assert avg["avg_monthly_expense"] == 4500.0
    assert avg["avg_transaction_expense"] == 2000.0
    assert avg["avg_daily_expense"] == 3000.0
    assert avg["months_count"] == 2
    assert avg["expense_txn_count"] == 3

    # Highest spending category for Dec
    top = get_highest_spending_category(txns, month="2026-12")
    assert top is not None
    assert top["category"] == "Food & Dining"
    assert top["total_amount"] == 3000.0
    assert top["share_pct"] == 50.0

    # Cumulative daily trend for Dec
    daily = calculate_daily_expense_trend(txns, month="2026-12")
    assert list(daily["date"]) == ["2026-12-04", "2026-12-08"]
    assert list(daily["daily_expense"]) == [4500.0, 1500.0]
    assert list(daily["cumulative_expense"]) == [4500.0, 6000.0]

    # Category month-to-month comparison (Dec vs Nov)
    cat_cmp = calculate_category_month_comparison(txns, "2026-12", "2026-11")
    diff_map = dict(zip(cat_cmp["category"], cat_cmp["difference"]))
    pct_map = dict(zip(cat_cmp["category"], cat_cmp["pct_change"]))
    assert diff_map["Food & Dining"] == 1000.0
    assert pct_map["Food & Dining"] == 50.0
    assert diff_map["Groceries"] == 500.0
    assert pct_map["Groceries"] == 50.0
    assert diff_map["Transport & Fuel"] == 1500.0
    assert pd.isna(pct_map["Transport & Fuel"])


def _extract_pdf_text_streams(pdf_bytes: bytes) -> str:
    """Decode ReportLab ASCII85Decode + FlateDecode PDF content streams for verification."""
    chunks = []
    for match in re.finditer(rb"stream[\r\n]+(.*?)endstream", pdf_bytes, flags=re.DOTALL):
        raw = match.group(1).strip()
        try:
            if raw.endswith(b"~>"):
                payload = raw[2:-2] if raw.startswith(b"<~") else raw[:-2]
                decoded_a85 = base64.a85decode(payload, adobe=False)
                chunks.append(zlib.decompress(decoded_a85).decode("latin1", errors="ignore"))
            else:
                chunks.append(zlib.decompress(raw).decode("latin1", errors="ignore"))
        except Exception:
            chunks.append(raw.decode("latin1", errors="ignore"))
    return "\n".join(chunks)


def test_pdf_and_csv_exports_contain_exact_monthly_figures(temp_db: SpendWiseDB) -> None:
    month = "2026-12"
    temp_db.add_transaction("2026-11-15", "expense", "Groceries", 1000, "UPI", "Prev month")
    temp_db.add_transaction("2026-12-01", "income", "Salary / Stipend", 40000, "Bank Transfer", "Dec Salary")
    temp_db.add_transaction("2026-12-05", "expense", "Rent & Housing", 10000, "UPI", "Dec Rent")
    temp_db.add_transaction("2026-12-08", "expense", "Food & Dining", 5000, "UPI", "Dec Meals")

    temp_db.upsert_budget(month, "Rent & Housing", 12000)   # 83.3% -> WARNING
    temp_db.upsert_budget(month, "Food & Dining", 4000)     # 125.0% -> EXCEEDED

    all_txns = temp_db.get_transactions()
    dec_txns = temp_db.get_transactions(month=month)
    budgets = temp_db.get_budgets(month=month)

    # CSV exports validation
    dec_csv = dataframe_to_csv_bytes(dec_txns).decode("utf-8")
    all_csv = dataframe_to_csv_bytes(all_txns).decode("utf-8")
    assert "2026-12-01" in dec_csv
    assert "2026-11-15" not in dec_csv
    assert "2026-11-15" in all_csv

    # PDF export validation
    pdf_bytes = generate_monthly_pdf_bytes(all_txns, budgets, month)
    assert pdf_bytes.startswith(b"%PDF-")
    extracted = _extract_pdf_text_streams(pdf_bytes)

    for expected in [
        "December 2026",
        "2026-12",
        "INR 40,000.00",
        "INR 15,000.00",
        "INR 25,000.00",
        "62.50%",
        "Rent & Housing",
        "Food & Dining",
        "WARNING",
        "EXCEEDED",
        "125.0%",
    ]:
        assert expected in extracted, f"Missing '{expected}' in PDF content"
