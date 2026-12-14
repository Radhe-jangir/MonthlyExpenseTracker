-- Useful SQL Queries for SpendWise (Academic / Viva Reference)

-- 1. Monthly Income, Expense, and Net Balance Summary
SELECT
    substr(date, 1, 7) AS month,
    COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
    COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS total_expense,
    COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE -amount END), 0) AS net_balance
FROM transactions
GROUP BY substr(date, 1, 7)
ORDER BY month DESC;

-- 2. Expense Breakdown by Category for a Selected Month (e.g., '2026-12')
SELECT
    category,
    COUNT(*) AS transaction_count,
    ROUND(SUM(amount), 2) AS total_spent
FROM transactions
WHERE type = 'expense'
  AND substr(date, 1, 7) = '2026-12'
GROUP BY category
ORDER BY total_spent DESC;

-- 3. Budget vs Actual Spending & Utilisation Percentage for a Month
SELECT
    b.month,
    b.category,
    b.amount AS budget_limit,
    COALESCE(SUM(t.amount), 0) AS actual_spent,
    ROUND(b.amount - COALESCE(SUM(t.amount), 0), 2) AS remaining_budget,
    ROUND((COALESCE(SUM(t.amount), 0) / b.amount) * 100.0, 2) AS utilisation_pct
FROM budgets b
LEFT JOIN transactions t
    ON t.category = b.category
   AND t.type = 'expense'
   AND substr(t.date, 1, 7) = b.month
WHERE b.month = '2026-12'
GROUP BY b.id, b.month, b.category, b.amount
ORDER BY utilisation_pct DESC;

-- 4. Payment Method Usage Summary (Expenses Only)
SELECT
    payment_method,
    COUNT(*) AS txn_count,
    ROUND(SUM(amount), 2) AS total_amount
FROM transactions
WHERE type = 'expense'
GROUP BY payment_method
ORDER BY total_amount DESC;

-- 5. Savings Goals Progress Overview
SELECT
    name,
    target_amount,
    current_amount,
    ROUND((current_amount / target_amount) * 100.0, 2) AS progress_pct,
    deadline
FROM savings_goals
ORDER BY deadline ASC;
