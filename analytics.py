"""
Business Logic & Financial Analytics Engine for SpendWise.
Pure Python + Pandas computations decoupled from Streamlit UI so this module
can be reused directly by a FastAPI backend or other clients in the future.
"""

from datetime import date, datetime
import pandas as pd

from config import BUDGET_EXCEEDED_THRESHOLD, BUDGET_WARNING_THRESHOLD


def filter_transactions_by_month(df: pd.DataFrame, month: str) -> pd.DataFrame:
    """Return transactions matching the selected YYYY-MM month."""
    if df.empty:
        return df.copy()
    return df[df["date"].astype(str).str.slice(0, 7) == month].copy()


def calculate_monthly_kpis(df: pd.DataFrame, month: str) -> dict:
    """
    Compute KPIs for a selected month:
    - total_income
    - total_expenses (income is strictly excluded)
    - net_balance = total_income - total_expenses
    - savings_rate = (net_balance / total_income) * 100 (0.0 if income <= 0)
    - transaction_count, income_count, expense_count
    """
    month_df = filter_transactions_by_month(df, month)
    if month_df.empty:
        return {
            "month": month,
            "total_income": 0.0,
            "total_expenses": 0.0,
            "net_balance": 0.0,
            "savings_rate": 0.0,
            "has_income": False,
            "transaction_count": 0,
            "income_count": 0,
            "expense_count": 0,
        }

    income_mask = month_df["type"] == "income"
    expense_mask = month_df["type"] == "expense"

    total_income = float(month_df.loc[income_mask, "amount"].sum())
    total_expenses = float(month_df.loc[expense_mask, "amount"].sum())
    net_balance = round(total_income - total_expenses, 2)

    if total_income > 0:
        savings_rate = round((net_balance / total_income) * 100.0, 2)
        has_income = True
    else:
        savings_rate = 0.0
        has_income = False

    return {
        "month": month,
        "total_income": round(total_income, 2),
        "total_expenses": round(total_expenses, 2),
        "net_balance": net_balance,
        "savings_rate": savings_rate,
        "has_income": has_income,
        "transaction_count": int(len(month_df)),
        "income_count": int(income_mask.sum()),
        "expense_count": int(expense_mask.sum()),
    }


def calculate_expense_by_category(df: pd.DataFrame, month: str | None = None) -> pd.DataFrame:
    """
    Aggregate expenses by category (strictly excluding income).
    Returns columns: category, total_amount, txn_count, share_pct.
    """
    columns = ["category", "total_amount", "txn_count", "share_pct"]
    if df.empty:
        return pd.DataFrame(columns=columns)

    scoped = filter_transactions_by_month(df, month) if month else df.copy()
    expenses = scoped[scoped["type"] == "expense"]
    if expenses.empty:
        return pd.DataFrame(columns=columns)

    grouped = (
        expenses.groupby("category", as_index=False)
        .agg(total_amount=("amount", "sum"), txn_count=("id", "count"))
        .sort_values(by="total_amount", ascending=False)
        .reset_index(drop=True)
    )
    total_exp = float(grouped["total_amount"].sum())
    grouped["total_amount"] = grouped["total_amount"].round(2)
    grouped["share_pct"] = (
        (grouped["total_amount"] / total_exp * 100.0).round(2) if total_exp > 0 else 0.0
    )
    return grouped[columns]


def get_highest_spending_category(df: pd.DataFrame, month: str | None = None) -> dict | None:
    """Return the top expense category dict or None if there are no expenses."""
    cat_df = calculate_expense_by_category(df, month=month)
    if cat_df.empty:
        return None
    top_row = cat_df.iloc[0]
    return {
        "category": str(top_row["category"]),
        "total_amount": float(top_row["total_amount"]),
        "txn_count": int(top_row["txn_count"]),
        "share_pct": float(top_row["share_pct"]),
    }


def calculate_expense_averages(df: pd.DataFrame, month: str | None = None) -> dict:
    """
    Compute average expense metrics from actual transaction records:
    - avg_monthly_expense: mean monthly expense across all recorded months
    - avg_transaction_expense: mean per-expense-transaction amount (scoped to `month` if provided)
    - avg_daily_expense: mean daily spend on days with expenses (scoped to `month` if provided)
    - months_count, expense_txn_count
    """
    if df.empty:
        return {
            "avg_monthly_expense": 0.0,
            "avg_transaction_expense": 0.0,
            "avg_daily_expense": 0.0,
            "months_count": 0,
            "expense_txn_count": 0,
        }

    trends = calculate_monthly_trends(df)
    avg_monthly = round(float(trends["expense"].mean()), 2) if not trends.empty else 0.0

    scoped = filter_transactions_by_month(df, month) if month else df.copy()
    expenses = scoped[scoped["type"] == "expense"]

    if expenses.empty:
        return {
            "avg_monthly_expense": avg_monthly,
            "avg_transaction_expense": 0.0,
            "avg_daily_expense": 0.0,
            "months_count": int(len(trends)),
            "expense_txn_count": 0,
        }

    avg_txn = round(float(expenses["amount"].mean()), 2)
    daily_totals = expenses.groupby("date")["amount"].sum()
    avg_daily = round(float(daily_totals.mean()), 2) if not daily_totals.empty else 0.0

    return {
        "avg_monthly_expense": avg_monthly,
        "avg_transaction_expense": avg_txn,
        "avg_daily_expense": avg_daily,
        "months_count": int(len(trends)),
        "expense_txn_count": int(len(expenses)),
    }


def calculate_monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute monthly income, expenses, net balance, and savings rate across all recorded months.
    Returns columns: month, income, expense, net_balance, savings_rate.
    """
    columns = ["month", "income", "expense", "net_balance", "savings_rate"]
    if df.empty:
        return pd.DataFrame(columns=columns)

    work = df.copy()
    work["month"] = work["date"].astype(str).str.slice(0, 7)

    pivoted = (
        work.pivot_table(
            index="month",
            columns="type",
            values="amount",
            aggfunc="sum",
            fill_value=0.0,
        )
        .reset_index()
    )

    if "income" not in pivoted.columns:
        pivoted["income"] = 0.0
    if "expense" not in pivoted.columns:
        pivoted["expense"] = 0.0

    pivoted["income"] = pivoted["income"].round(2)
    pivoted["expense"] = pivoted["expense"].round(2)
    pivoted["net_balance"] = (pivoted["income"] - pivoted["expense"]).round(2)
    pivoted["savings_rate"] = pivoted.apply(
        lambda row: round((row["net_balance"] / row["income"]) * 100.0, 2)
        if row["income"] > 0
        else 0.0,
        axis=1,
    )
    return pivoted[columns].sort_values(by="month", ascending=True).reset_index(drop=True)


def calculate_daily_expense_trend(df: pd.DataFrame, month: str) -> pd.DataFrame:
    """Return daily expense totals and cumulative spending for a selected month."""
    columns = ["date", "daily_expense", "cumulative_expense"]
    month_df = filter_transactions_by_month(df, month)
    if month_df.empty:
        return pd.DataFrame(columns=columns)

    expenses = month_df[month_df["type"] == "expense"]
    if expenses.empty:
        return pd.DataFrame(columns=columns)

    daily = (
        expenses.groupby("date", as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "daily_expense"})
        .sort_values("date")
        .reset_index(drop=True)
    )
    daily["daily_expense"] = daily["daily_expense"].round(2)
    daily["cumulative_expense"] = daily["daily_expense"].cumsum().round(2)
    return daily[columns]


def calculate_month_comparison(df: pd.DataFrame, current_month: str, previous_month: str | None = None) -> dict:
    """
    Compare current_month KPIs against previous_month (defaults to calendar previous month).
    """
    if previous_month is None:
        dt = datetime.strptime(current_month, "%Y-%m")
        if dt.month == 1:
            previous_month = f"{dt.year - 1:04d}-12"
        else:
            previous_month = f"{dt.year:04d}-{dt.month - 1:02d}"

    curr_kpi = calculate_monthly_kpis(df, current_month)
    prev_kpi = calculate_monthly_kpis(df, previous_month)

    def pct_delta(curr: float, prev: float) -> float | None:
        if prev <= 0:
            return None
        return round(((curr - prev) / prev) * 100.0, 2)

    return {
        "current_month": current_month,
        "previous_month": previous_month,
        "current": curr_kpi,
        "previous": prev_kpi,
        "income_diff": round(curr_kpi["total_income"] - prev_kpi["total_income"], 2),
        "expense_diff": round(curr_kpi["total_expenses"] - prev_kpi["total_expenses"], 2),
        "balance_diff": round(curr_kpi["net_balance"] - prev_kpi["net_balance"], 2),
        "income_pct_change": pct_delta(curr_kpi["total_income"], prev_kpi["total_income"]),
        "expense_pct_change": pct_delta(curr_kpi["total_expenses"], prev_kpi["total_expenses"]),
    }


def calculate_category_month_comparison(
    df: pd.DataFrame,
    current_month: str,
    previous_month: str,
) -> pd.DataFrame:
    """
    Compare category-level expenses between `current_month` and `previous_month`.
    Returns columns: category, current_amount, previous_amount, difference, pct_change.
    """
    columns = ["category", "current_amount", "previous_amount", "difference", "pct_change"]
    if df.empty:
        return pd.DataFrame(columns=columns)

    curr_cat = calculate_expense_by_category(df, month=current_month)[["category", "total_amount"]].rename(
        columns={"total_amount": "current_amount"}
    )
    prev_cat = calculate_expense_by_category(df, month=previous_month)[["category", "total_amount"]].rename(
        columns={"total_amount": "previous_amount"}
    )

    merged = pd.merge(curr_cat, prev_cat, on="category", how="outer").fillna(0.0)
    if merged.empty:
        return pd.DataFrame(columns=columns)

    merged["current_amount"] = merged["current_amount"].round(2)
    merged["previous_amount"] = merged["previous_amount"].round(2)
    merged["difference"] = (merged["current_amount"] - merged["previous_amount"]).round(2)
    merged["pct_change"] = merged.apply(
        lambda r: round(((r["current_amount"] - r["previous_amount"]) / r["previous_amount"]) * 100.0, 2)
        if r["previous_amount"] > 0
        else None,
        axis=1,
    )
    return merged.sort_values(by=["current_amount", "previous_amount"], ascending=False).reset_index(drop=True)[columns]


def calculate_budget_utilisation(
    transactions_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    month: str,
) -> pd.DataFrame:
    """
    Join budgets for `month` with actual expenses for `month` (never counting income).
    Computes:
    - actual_spent
    - remaining_budget (budget - actual_spent)
    - utilisation_pct = (actual_spent / budget_amount) * 100
    - status: 'EXCEEDED' (>= 100%), 'WARNING' (>= 80%), 'OK' (< 80%)
    """
    columns = [
        "id",
        "month",
        "category",
        "budget_amount",
        "actual_spent",
        "remaining_budget",
        "utilisation_pct",
        "status",
    ]
    if budgets_df.empty:
        return pd.DataFrame(columns=columns)

    month_budgets = budgets_df[budgets_df["month"] == month].copy()
    if month_budgets.empty:
        return pd.DataFrame(columns=columns)

    cat_expenses = calculate_expense_by_category(transactions_df, month=month)
    spent_map = (
        dict(zip(cat_expenses["category"], cat_expenses["total_amount"]))
        if not cat_expenses.empty
        else {}
    )

    rows = []
    for _, b_row in month_budgets.iterrows():
        budget_amt = float(b_row["amount"])
        actual = float(spent_map.get(b_row["category"], 0.0))
        remaining = round(budget_amt - actual, 2)
        utilisation = round((actual / budget_amt) * 100.0, 2) if budget_amt > 0 else 0.0

        if utilisation >= BUDGET_EXCEEDED_THRESHOLD:
            status = "EXCEEDED"
        elif utilisation >= BUDGET_WARNING_THRESHOLD:
            status = "WARNING"
        else:
            status = "OK"

        rows.append(
            {
                "id": int(b_row["id"]),
                "month": month,
                "category": str(b_row["category"]),
                "budget_amount": round(budget_amt, 2),
                "actual_spent": round(actual, 2),
                "remaining_budget": remaining,
                "utilisation_pct": utilisation,
                "status": status,
            }
        )

    result = pd.DataFrame(rows, columns=columns)
    return result.sort_values(by="utilisation_pct", ascending=False).reset_index(drop=True)


def calculate_goals_progress(goals_df: pd.DataFrame, reference_date: date | None = None) -> pd.DataFrame:
    """Enrich savings goals DataFrame with progress percentage, remaining amount, and days left."""
    columns = [
        "id",
        "name",
        "target_amount",
        "current_amount",
        "remaining_amount",
        "progress_pct",
        "deadline",
        "days_remaining",
        "status",
        "notes",
    ]
    if goals_df.empty:
        return pd.DataFrame(columns=columns)

    ref = reference_date or date.today()
    rows = []
    for _, g in goals_df.iterrows():
        target = float(g["target_amount"])
        current = float(g["current_amount"])
        remaining = round(max(target - current, 0.0), 2)
        progress = round(min((current / target) * 100.0, 100.0), 2) if target > 0 else 0.0
        deadline_dt = datetime.strptime(str(g["deadline"]), "%Y-%m-%d").date()
        days_left = (deadline_dt - ref).days

        if current >= target:
            status = "Completed"
        elif days_left < 0:
            status = "Overdue"
        else:
            status = "In Progress"

        rows.append(
            {
                "id": int(g["id"]),
                "name": str(g["name"]),
                "target_amount": round(target, 2),
                "current_amount": round(current, 2),
                "remaining_amount": remaining,
                "progress_pct": progress,
                "deadline": str(g["deadline"]),
                "days_remaining": int(days_left),
                "status": status,
                "notes": str(g.get("notes", "")),
            }
        )

    return pd.DataFrame(rows, columns=columns)
