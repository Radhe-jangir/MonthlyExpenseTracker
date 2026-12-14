# Viva Preparation Guide — SpendWise

This guide helps you explain and defend SpendWise confidently during a BCA project viva.

---

## 1. Project Overview (30-Second Pitch)
> "SpendWise is an independent personal finance analytics prototype built with Python, Streamlit, SQLite, Pandas, Plotly, and ReportLab. It tracks monthly income and expenses in INR (₹), enforces category budgets with 80% warning and 100% exceeded alerts, visualizes spending trends, tracks savings goals, and exports monthly statements to CSV and PDF."

---

## 2. Why This Architecture?
- **Separation of Concerns**:
  - `database.py`: Only handles SQLite persistence and parameterized SQL queries.
  - `analytics.py`: Pure Pandas/Python calculations (no Streamlit UI calls).
  - `reports.py`: ReportLab PDF generation.
  - `utils.py`: Validation rules and INR currency formatting.
  - `ui/*.py`: Streamlit views and Plotly visualizations.
- **Future Scalability (FastAPI + React / React Native)**:
  - If asked *"How would you turn this into a mobile or React app?"*, answer:
    *"Because `database.py` and `analytics.py` contain zero Streamlit dependencies, we can expose their functions through FastAPI endpoints and connect a React web app or React Native mobile app directly."*

---

## 3. Database Design & Security Questions
**Q1: Why SQLite instead of CSV files or Excel?**  
- SQLite provides ACID transactions, primary keys, `CHECK` constraints (`amount > 0`), `UNIQUE` constraints (`(month, category)`), and indexed queries (`idx_transactions_date`), preventing corrupted or inconsistent rows.

**Q2: How do you prevent SQL Injection?**  
- Every SQL query in `database.py` uses **parameterized placeholders (`?`)** with `sqlite3` rather than string concatenation or f-strings for user values.

**Q3: Why store dates as `YYYY-MM-DD` and months as `YYYY-MM`?**  
- ISO 8601 strings sort lexicographically in chronological order (`ORDER BY date DESC`), work cleanly with SQLite `substr(date, 1, 7)` for monthly grouping, and parse unambiguously across Python and JavaScript.

---

## 4. Business Rules & Formulas
1. **Net Balance** = `Total Income - Total Expenses`
2. **Savings Rate** = `(Total Income - Total Expenses) / Total Income * 100`
   - *Edge Case*: If `Total Income == 0`, division by zero is prevented and savings rate safely returns `0.0%` (`has_income = False`).
3. **Budget Utilisation** = `Actual Category Expense / Category Budget * 100`
   - Income records are strictly excluded (`type = 'expense'`) so refunds or income never distort expense totals or budget utilisation.
   - Alerts: `>= 80%` triggers **WARNING**, `>= 100%` triggers **EXCEEDED**.
4. **Live Consistency**: Editing or deleting any transaction updates SQLite immediately; Streamlit re-queries the database and recalculates all KPIs, charts, and budget alerts dynamically.

---

## 5. Key SQL Queries to Show in Viva
All reference queries are stored in [sql/queries.sql](../sql/queries.sql):
- **Monthly Income vs Expense**: Uses conditional aggregation `SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END)`.
- **Budget Utilisation**: Uses `LEFT JOIN` between `budgets` and `transactions` on `category` and `substr(date, 1, 7) = month` so categories with zero spending still appear as 0% utilised.

---

## 6. Common Viva Questions & Crisp Answers
- **Q: Is the data in the app real?**  
  No. The built-in sample dataset is 100% fictional and labelled `[Sample]`. Users can clear it with one click and enter their own INR amounts.
- **Q: Why ReportLab for PDF instead of browser print?**  
  ReportLab generates deterministic, structured A4 PDF documents directly in Python memory (`BytesIO`), suitable for automated monthly archiving and future FastAPI download endpoints.
- **Q: What happens if someone enters a negative amount or invalid date?**  
  `utils.py` raises `ValidationError` before hitting SQLite, and SQLite's `CHECK (amount > 0)` acts as a second line of defense at the database layer.
