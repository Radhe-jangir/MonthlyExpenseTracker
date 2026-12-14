"""
SQLite Database Layer for SpendWise.
Handles automatic schema initialization, parameterized CRUD operations,
and clearly labelled fictional sample data generation.
"""

from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
import sqlite3
from typing import Iterator

import pandas as pd

import config
from config import DEFAULT_CATEGORIES, TRANSACTION_TYPES
from utils import (
    ValidationError,
    validate_iso_date,
    validate_iso_month,
    validate_non_negative_amount,
    validate_positive_amount,
    validate_positive_id,
    validate_required_text,
    validate_transaction_payload,
)


class SpendWiseDB:
    """Encapsulates all SQLite persistence logic for SpendWise."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path if db_path is not None else config.DB_PATH)
        self.initialize_database()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_database(self) -> None:
        """Create required tables, indexes, and default categories if missing."""
        with self._connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE CHECK (length(trim(name)) > 0),
                    type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                    color TEXT NOT NULL DEFAULT '#6366F1',
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL CHECK (date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
                    type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                    category TEXT NOT NULL CHECK (length(trim(category)) > 0),
                    amount REAL NOT NULL CHECK (amount > 0),
                    payment_method TEXT NOT NULL CHECK (length(trim(payment_method)) > 0),
                    description TEXT NOT NULL DEFAULT '',
                    is_sample INTEGER NOT NULL DEFAULT 0 CHECK (is_sample IN (0, 1)),
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    month TEXT NOT NULL CHECK (month GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'),
                    category TEXT NOT NULL CHECK (length(trim(category)) > 0),
                    amount REAL NOT NULL CHECK (amount > 0),
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                    UNIQUE (month, category)
                );

                CREATE TABLE IF NOT EXISTS savings_goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE CHECK (length(trim(name)) > 0),
                    target_amount REAL NOT NULL CHECK (target_amount > 0),
                    current_amount REAL NOT NULL DEFAULT 0 CHECK (current_amount >= 0),
                    deadline TEXT NOT NULL CHECK (deadline GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
                CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type);
                CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category);
                CREATE INDEX IF NOT EXISTS idx_budgets_month ON budgets(month);
                """
            )
            for name, cat_type, color in DEFAULT_CATEGORIES:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO categories (name, type, color)
                    VALUES (?, ?, ?)
                    """,
                    (name, cat_type, color),
                )

    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------
    def get_categories(self, txn_type: str | None = None) -> pd.DataFrame:
        """Return categories filtered optionally by 'income' or 'expense'."""
        columns = ["id", "name", "type", "color"]
        with self._connection() as conn:
            if txn_type is not None:
                clean_type = validate_required_text(txn_type, "Category type").lower()
                if clean_type not in TRANSACTION_TYPES:
                    raise ValidationError(f"Category type must be one of: {', '.join(TRANSACTION_TYPES)}.")
                rows = conn.execute(
                    "SELECT id, name, type, color FROM categories WHERE type = ? ORDER BY name ASC",
                    (clean_type,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, name, type, color FROM categories ORDER BY type ASC, name ASC"
                ).fetchall()
        if not rows:
            return pd.DataFrame(columns=columns)
        return pd.DataFrame([dict(r) for r in rows], columns=columns)

    def add_category(self, name: str, cat_type: str, color: str = "#6366F1") -> int:
        """Insert a custom category."""
        clean_name = validate_required_text(name, "Category name")
        clean_type = validate_required_text(cat_type, "Category type").lower()
        if clean_type not in ("income", "expense"):
            raise ValidationError("Category type must be 'income' or 'expense'.")
        with self._connection() as conn:
            cur = conn.execute(
                "INSERT INTO categories (name, type, color) VALUES (?, ?, ?)",
                (clean_name, clean_type, color),
            )
            return int(cur.lastrowid)

    # ------------------------------------------------------------------
    # Transactions CRUD
    # ------------------------------------------------------------------
    def add_transaction(
        self,
        txn_date: str | date,
        txn_type: str,
        category: str,
        amount: float | int | str,
        payment_method: str,
        description: str = "",
        is_sample: int = 0,
    ) -> int:
        """Validate and insert a new transaction, returning its row ID."""
        payload = validate_transaction_payload(
            txn_date=txn_date,
            txn_type=txn_type,
            category=category,
            amount=amount,
            payment_method=payment_method,
            description=description,
        )
        sample_flag = 1 if is_sample else 0
        with self._connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO transactions
                    (date, type, category, amount, payment_method, description, is_sample)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload["date"],
                    payload["type"],
                    payload["category"],
                    payload["amount"],
                    payload["payment_method"],
                    payload["description"],
                    sample_flag,
                ),
            )
            return int(cur.lastrowid)

    def update_transaction(
        self,
        txn_id: int,
        txn_date: str | date,
        txn_type: str,
        category: str,
        amount: float | int | str,
        payment_method: str,
        description: str = "",
    ) -> bool:
        """Update an existing transaction by ID. Returns True if a row was updated."""
        clean_id = validate_positive_id(txn_id, "Transaction ID")
        payload = validate_transaction_payload(
            txn_date=txn_date,
            txn_type=txn_type,
            category=category,
            amount=amount,
            payment_method=payment_method,
            description=description,
        )
        with self._connection() as conn:
            cur = conn.execute(
                """
                UPDATE transactions
                SET date = ?,
                    type = ?,
                    category = ?,
                    amount = ?,
                    payment_method = ?,
                    description = ?,
                    updated_at = datetime('now')
                WHERE id = ?
                """,
                (
                    payload["date"],
                    payload["type"],
                    payload["category"],
                    payload["amount"],
                    payload["payment_method"],
                    payload["description"],
                    clean_id,
                ),
            )
            return cur.rowcount > 0

    def delete_transaction(self, txn_id: int) -> bool:
        """Delete a transaction by ID. Returns True if deleted."""
        clean_id = validate_positive_id(txn_id, "Transaction ID")
        with self._connection() as conn:
            cur = conn.execute("DELETE FROM transactions WHERE id = ?", (clean_id,))
            return cur.rowcount > 0

    def get_transaction_by_id(self, txn_id: int) -> dict | None:
        """Fetch a single transaction record as a dictionary."""
        clean_id = validate_positive_id(txn_id, "Transaction ID")
        with self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM transactions WHERE id = ?",
                (clean_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_transactions(
        self,
        month: str | None = None,
        txn_type: str | None = None,
        category: str | None = None,
        payment_method: str | None = None,
        search_query: str | None = None,
    ) -> pd.DataFrame:
        """Fetch transactions with optional parameterized filters."""
        clauses = []
        params: list = []

        if month is not None and str(month).strip() != "":
            clean_month = validate_iso_month(month)
            clauses.append("substr(date, 1, 7) = ?")
            params.append(clean_month)
        if txn_type is not None and str(txn_type).strip() != "" and str(txn_type).strip().lower() != "all":
            clean_type = validate_required_text(txn_type, "Transaction type").lower()
            if clean_type not in TRANSACTION_TYPES:
                raise ValidationError(f"Transaction type must be one of: {', '.join(TRANSACTION_TYPES)}.")
            clauses.append("type = ?")
            params.append(clean_type)
        if category and category != "All":
            clauses.append("category = ?")
            params.append(validate_required_text(category, "Category"))
        if payment_method and payment_method != "All":
            clauses.append("payment_method = ?")
            params.append(validate_required_text(payment_method, "Payment method"))
        if search_query and search_query.strip():
            like_val = f"%{search_query.strip()}%"
            clauses.append("(description LIKE ? OR category LIKE ? OR payment_method LIKE ?)")
            params.extend([like_val, like_val, like_val])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT id, date, type, category, amount, payment_method, description, is_sample, created_at
            FROM transactions
            {where_sql}
            ORDER BY date DESC, id DESC
        """
        with self._connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()

        columns = [
            "id",
            "date",
            "type",
            "category",
            "amount",
            "payment_method",
            "description",
            "is_sample",
            "created_at",
        ]
        if not rows:
            return pd.DataFrame(columns=columns)
        return pd.DataFrame([dict(r) for r in rows], columns=columns)

    def get_available_months(self) -> list[str]:
        """Return sorted descending list of distinct YYYY-MM months present in transactions or budgets."""
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT DISTINCT substr(date, 1, 7) AS month FROM transactions
                UNION
                SELECT DISTINCT month FROM budgets
                ORDER BY month DESC
                """
            ).fetchall()
        return [r["month"] for r in rows if r["month"]]

    # ------------------------------------------------------------------
    # Budgets CRUD
    # ------------------------------------------------------------------
    def upsert_budget(self, month: str, category: str, amount: float | int | str) -> int:
        """Create or update a monthly category budget."""
        clean_month = validate_iso_month(month)
        clean_cat = validate_required_text(category, "Category")
        clean_amount = validate_positive_amount(amount, "Budget amount")

        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO budgets (month, category, amount)
                VALUES (?, ?, ?)
                ON CONFLICT(month, category) DO UPDATE SET
                    amount = excluded.amount,
                    updated_at = datetime('now')
                """,
                (clean_month, clean_cat, clean_amount),
            )
            row = conn.execute(
                "SELECT id FROM budgets WHERE month = ? AND category = ?",
                (clean_month, clean_cat),
            ).fetchone()
            return int(row["id"])

    def get_budgets(self, month: str | None = None) -> pd.DataFrame:
        """Return budgets optionally filtered by month (YYYY-MM)."""
        with self._connection() as conn:
            if month:
                clean_month = validate_iso_month(month)
                rows = conn.execute(
                    """
                    SELECT id, month, category, amount
                    FROM budgets
                    WHERE month = ?
                    ORDER BY category ASC
                    """,
                    (clean_month,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, month, category, amount
                    FROM budgets
                    ORDER BY month DESC, category ASC
                    """
                ).fetchall()

        columns = ["id", "month", "category", "amount"]
        if not rows:
            return pd.DataFrame(columns=columns)
        return pd.DataFrame([dict(r) for r in rows], columns=columns)

    def delete_budget(self, budget_id: int) -> bool:
        """Delete a budget entry by ID."""
        clean_id = validate_positive_id(budget_id, "Budget ID")
        with self._connection() as conn:
            cur = conn.execute("DELETE FROM budgets WHERE id = ?", (clean_id,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Savings Goals CRUD
    # ------------------------------------------------------------------
    def add_savings_goal(
        self,
        name: str,
        target_amount: float | int | str,
        current_amount: float | int | str,
        deadline: str | date,
        notes: str = "",
    ) -> int:
        """Create a new savings goal."""
        clean_name = validate_required_text(name, "Goal name")
        clean_target = validate_positive_amount(target_amount, "Target amount")
        clean_current = validate_non_negative_amount(current_amount, "Current saved amount")
        clean_deadline = validate_iso_date(deadline)
        clean_notes = (notes or "").strip()

        with self._connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO savings_goals (name, target_amount, current_amount, deadline, notes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_name, clean_target, clean_current, clean_deadline, clean_notes),
            )
            return int(cur.lastrowid)

    def update_savings_goal(
        self,
        goal_id: int,
        name: str,
        target_amount: float | int | str,
        current_amount: float | int | str,
        deadline: str | date,
        notes: str = "",
    ) -> bool:
        """Update an existing savings goal."""
        clean_id = validate_positive_id(goal_id, "Goal ID")
        clean_name = validate_required_text(name, "Goal name")
        clean_target = validate_positive_amount(target_amount, "Target amount")
        clean_current = validate_non_negative_amount(current_amount, "Current saved amount")
        clean_deadline = validate_iso_date(deadline)
        clean_notes = notes.strip() if isinstance(notes, str) else str(notes or "").strip()

        with self._connection() as conn:
            cur = conn.execute(
                """
                UPDATE savings_goals
                SET name = ?,
                    target_amount = ?,
                    current_amount = ?,
                    deadline = ?,
                    notes = ?,
                    updated_at = datetime('now')
                WHERE id = ?
                """,
                (clean_name, clean_target, clean_current, clean_deadline, clean_notes, clean_id),
            )
            return cur.rowcount > 0

    def delete_savings_goal(self, goal_id: int) -> bool:
        """Delete a savings goal by ID."""
        clean_id = validate_positive_id(goal_id, "Goal ID")
        with self._connection() as conn:
            cur = conn.execute("DELETE FROM savings_goals WHERE id = ?", (clean_id,))
            return cur.rowcount > 0

    def get_savings_goals(self) -> pd.DataFrame:
        """Return all savings goals ordered by deadline."""
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT id, name, target_amount, current_amount, deadline, notes
                FROM savings_goals
                ORDER BY deadline ASC
                """
            ).fetchall()
        columns = ["id", "name", "target_amount", "current_amount", "deadline", "notes"]
        if not rows:
            return pd.DataFrame(columns=columns)
        return pd.DataFrame([dict(r) for r in rows], columns=columns)

    # ------------------------------------------------------------------
    # Sample Data Management & Reset
    # ------------------------------------------------------------------
    def has_any_data(self) -> bool:
        """Check whether transactions, budgets, or savings goals exist."""
        with self._connection() as conn:
            row = conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM transactions)
                    + (SELECT COUNT(*) FROM budgets)
                    + (SELECT COUNT(*) FROM savings_goals) AS total_rows
                """
            ).fetchone()
        return int(row["total_rows"]) > 0

    def clear_all_data(self) -> None:
        """Clear all user/sample transactions, budgets, and savings goals (keeps categories)."""
        with self._connection() as conn:
            conn.execute("DELETE FROM transactions")
            conn.execute("DELETE FROM budgets")
            conn.execute("DELETE FROM savings_goals")

    def seed_sample_data(self, reference_date: date | None = None, replace_existing: bool = False) -> dict:
        """
        Populate 3 months of clearly labelled FICTIONAL demonstration data.
        Returns summary counts of inserted records.
        """
        ref = reference_date or date.today()
        if replace_existing:
            self.clear_all_data()

        def month_offset(base: date, offset_months: int) -> tuple[int, int]:
            total_months = base.year * 12 + (base.month - 1) - offset_months
            yr = total_months // 12
            mo = (total_months % 12) + 1
            return yr, mo

        m0_y, m0_m = month_offset(ref, 0)  # Current month
        m1_y, m1_m = month_offset(ref, 1)  # 1 month ago
        m2_y, m2_m = month_offset(ref, 2)  # 2 months ago

        def d(yr: int, mo: int, day: int) -> str:
            # Clamp day to 28 so every month is valid (including Feb)
            safe_day = min(max(1, day), 28)
            return f"{yr:04d}-{mo:02d}-{safe_day:02d}"

        m0_str = f"{m0_y:04d}-{m0_m:02d}"
        m1_str = f"{m1_y:04d}-{m1_m:02d}"

        sample_txns = [
            # Two months ago (fictional)
            (d(m2_y, m2_m, 1), "income", "Salary / Stipend", 32000.0, "Bank Transfer", "[Sample] Monthly Internship Stipend"),
            (d(m2_y, m2_m, 3), "expense", "Rent & Housing", 9500.0, "UPI", "[Sample] Shared Hostel / PG Rent"),
            (d(m2_y, m2_m, 5), "expense", "Groceries", 2850.0, "UPI", "[Sample] Weekly Supermarket Basket"),
            (d(m2_y, m2_m, 9), "expense", "Utilities & Bills", 1450.0, "Net Banking", "[Sample] Broadband & Electricity Share"),
            (d(m2_y, m2_m, 12), "expense", "Food & Dining", 1850.0, "UPI", "[Sample] College Canteen & Dinner"),
            (d(m2_y, m2_m, 16), "expense", "Transport & Fuel", 1200.0, "UPI", "[Sample] Metro Pass & Auto Rides"),
            (d(m2_y, m2_m, 20), "income", "Freelance", 6500.0, "Bank Transfer", "[Sample] Fictional Web Design Project"),
            (d(m2_y, m2_m, 24), "expense", "Education & Books", 1600.0, "Debit Card", "[Sample] Python Reference Textbooks"),
            (d(m2_y, m2_m, 27), "expense", "Entertainment", 900.0, "UPI", "[Sample] Weekend Movie & Snacks"),

            # One month ago (fictional)
            (d(m1_y, m1_m, 1), "income", "Salary / Stipend", 32000.0, "Bank Transfer", "[Sample] Monthly Internship Stipend"),
            (d(m1_y, m1_m, 2), "expense", "Rent & Housing", 9500.0, "UPI", "[Sample] Shared Hostel / PG Rent"),
            (d(m1_y, m1_m, 6), "expense", "Groceries", 3400.0, "Debit Card", "[Sample] Monthly Ration & Fresh Produce"),
            (d(m1_y, m1_m, 8), "expense", "Utilities & Bills", 1520.0, "Net Banking", "[Sample] Mobile Recharge & Wi-Fi"),
            (d(m1_y, m1_m, 11), "expense", "Food & Dining", 2650.0, "UPI", "[Sample] Team Lunch & Cafe"),
            (d(m1_y, m1_m, 14), "expense", "Healthcare", 1100.0, "Cash", "[Sample] Dental Checkup & Pharmacy"),
            (d(m1_y, m1_m, 18), "expense", "Transport & Fuel", 1450.0, "UPI", "[Sample] Commute & Cab Bookings"),
            (d(m1_y, m1_m, 21), "income", "Freelance", 4800.0, "Bank Transfer", "[Sample] Fictional UI Prototype Task"),
            (d(m1_y, m1_m, 23), "expense", "Shopping", 2900.0, "Credit Card", "[Sample] Formal Shirt for Viva Presentation"),
            (d(m1_y, m1_m, 26), "expense", "Entertainment", 1150.0, "UPI", "[Sample] Streaming Subscription & Outing"),

            # Current month (fictional - triggers normal, 80% warning, and 100%+ exceeded alerts)
            (d(m0_y, m0_m, 1), "income", "Salary / Stipend", 35000.0, "Bank Transfer", "[Sample] Monthly Stipend"),
            (d(m0_y, m0_m, 2), "expense", "Rent & Housing", 9500.0, "UPI", "[Sample] PG Room Rent"),
            (d(m0_y, m0_m, 4), "expense", "Groceries", 2550.0, "UPI", "[Sample] Groceries & Household Essentials"),
            (d(m0_y, m0_m, 5), "expense", "Utilities & Bills", 1620.0, "Net Banking", "[Sample] Electricity & Fiber Internet"),
            (d(m0_y, m0_m, 7), "expense", "Food & Dining", 3450.0, "UPI", "[Sample] Mess Meals & Cafe Visits"),
            (d(m0_y, m0_m, 9), "expense", "Transport & Fuel", 1320.0, "UPI", "[Sample] Metro Smart Card & Bus"),
            (d(m0_y, m0_m, 10), "income", "Allowance / Gift", 3000.0, "UPI", "[Sample] Family Support Allowance"),
            (d(m0_y, m0_m, 11), "expense", "Education & Books", 1950.0, "Debit Card", "[Sample] Online Course & Study Material"),
            (d(m0_y, m0_m, 12), "expense", "Shopping", 2100.0, "Credit Card", "[Sample] Wireless Mouse & Backpack"),
            (d(m0_y, m0_m, 13), "expense", "Entertainment", 850.0, "UPI", "[Sample] Music & Weekend Cinema"),
        ]

        sample_budgets = [
            # Current month budgets tailored to show OK, Warning (>=80%), and Exceeded (>=100%)
            (m0_str, "Rent & Housing", 10000.0),      # 95% -> Warning
            (m0_str, "Food & Dining", 3000.0),        # 115% -> Exceeded
            (m0_str, "Groceries", 3000.0),            # 85% -> Warning
            (m0_str, "Transport & Fuel", 2000.0),     # 66% -> OK
            (m0_str, "Utilities & Bills", 1800.0),    # 90% -> Warning
            (m0_str, "Education & Books", 2500.0),    # 78% -> OK
            (m0_str, "Shopping", 2000.0),             # 105% -> Exceeded
            (m0_str, "Entertainment", 1500.0),        # 56.7% -> OK
            # Previous month budgets
            (m1_str, "Rent & Housing", 10000.0),
            (m1_str, "Food & Dining", 2800.0),
            (m1_str, "Groceries", 3200.0),
        ]

        sample_goals = [
            (
                "[Sample] Emergency Student Fund",
                50000.0,
                32500.0,
                (ref + timedelta(days=150)).isoformat(),
                "Fictional 3-month living expense reserve",
            ),
            (
                "[Sample] Developer Laptop Upgrade",
                65000.0,
                24000.0,
                (ref + timedelta(days=240)).isoformat(),
                "Fictional savings target for programming workstation",
            ),
            (
                "[Sample] Certification Exam Fee",
                12000.0,
                9600.0,
                (ref + timedelta(days=45)).isoformat(),
                "Fictional cloud/python certification fund",
            ),
        ]

        txn_count = 0
        for row in sample_txns:
            self.add_transaction(*row, is_sample=1)
            txn_count += 1

        budget_count = 0
        for b_month, b_cat, b_amt in sample_budgets:
            self.upsert_budget(b_month, b_cat, b_amt)
            budget_count += 1

        goal_count = 0
        for g_name, g_target, g_curr, g_dead, g_notes in sample_goals:
            try:
                self.add_savings_goal(g_name, g_target, g_curr, g_dead, g_notes)
                goal_count += 1
            except sqlite3.IntegrityError:
                # Skip duplicate sample goal name if seed is clicked without clearing
                pass

        return {
            "transactions": txn_count,
            "budgets": budget_count,
            "goals": goal_count,
        }
