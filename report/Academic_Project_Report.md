# Academic Project Report (Draft)

## SpendWise – Smart Monthly Expense Tracker and Personal Finance Analytics System

**Program:** Bachelor of Computer Applications (BCA)  
**Project Type:** Independent Educational Prototype  
**Technology Stack:** Python 3.13, Streamlit, SQLite, Pandas, Plotly, ReportLab

---

## 1. Abstract

Personal expense tracking is essential for students and early-career professionals to build financial awareness, control discretionary spending, and plan savings. Many spreadsheet-based workflows are error-prone and lack visual feedback or automated budget threshold alerts. **SpendWise** is a modular, database-backed personal finance analytics web application built with Python and Streamlit. It stores transactions, monthly category budgets, and savings goals in an embedded SQLite database with strict data integrity constraints, computes financial metrics using Pandas, visualizes patterns using Plotly, and exports monthly statements to CSV and PDF using ReportLab.

---

## 2. Problem Statement & Objectives

### 2.1 Problem Statement
Manual tracking in notebooks or unvalidated spreadsheets makes it difficult to:
- Separate income from expenses accurately across months.
- Monitor category budgets proactively before overspending occurs.
- Generate monthly summaries and portable financial statements quickly.

### 2.2 Objectives
1. Design a normalized SQLite database with primary keys, `NOT NULL`, and `CHECK` constraints.
2. Implement full CRUD operations (Add, Edit, Delete, Search, Filter, Sort) for transactions.
3. Enforce accurate financial formulas (Net Balance, Savings Rate with zero-income safety, Budget Utilisation).
4. Provide budget warning alerts at **80%** and exceeded alerts at **100%**.
5. Deliver interactive analytics charts and downloadable CSV/PDF monthly reports.
6. Structure the codebase cleanly so future REST APIs (FastAPI) and web/mobile clients (React/React Native) can reuse the business logic layer.

---

## 3. System Architecture

SpendWise follows a **four-layer modular architecture**:

1. **Presentation Layer (`app.py`, `ui/*.py`)**: Streamlit multipage dashboard with dark fintech styling, sidebar navigation, month selector, and Plotly charts.
2. **Analytics & Business Logic Layer (`analytics.py`, `utils.py`)**: Pure Python and Pandas functions for KPI calculations, trend analysis, budget utilisation, and input validation.
3. **Reporting Layer (`reports.py`)**: ReportLab PDF generation and CSV serialization.
4. **Data Persistence Layer (`database.py`, `sql/schema.sql`)**: SQLite connection handling, automatic table initialization, parameterized SQL queries, and sample dataset seeding.

```text
[ Streamlit UI (ui/*) ]  --->  [ Analytics & Validation (analytics.py, utils.py) ]
         |                                      |
         v                                      v
[ ReportLab PDF (reports.py) ]         [ SQLite DAL (database.py) ] ---> [ spendwise.db ]
```

---

## 4. Database Design

The SQLite database (`data/spendwise.db`) consists of four tables:

1. **`categories`**: Stores income/expense category names, types (`'income'` or `'expense'`), and color hex codes.
2. **`transactions`**: Stores financial entries with ISO dates (`YYYY-MM-DD`), type, category, positive `amount` (`CHECK (amount > 0)`), payment method, description, and `is_sample` flag.
3. **`budgets`**: Stores monthly category limits (`month` in `YYYY-MM`, `amount > 0`) with `UNIQUE (month, category)`.
4. **`savings_goals`**: Stores goal name, `target_amount > 0`, `current_amount >= 0`, `deadline` (`YYYY-MM-DD`), and notes.

*(See [sql/schema.sql](../sql/schema.sql) for the complete DDL.)*

---

## 5. Core Financial Formulas

- **Net Balance:** $\text{Net Balance} = \text{Total Income} - \text{Total Expenses}$
- **Savings Rate (%):**
  $$\text{Savings Rate} = \begin{cases} \dfrac{\text{Total Income} - \text{Total Expenses}}{\text{Total Income}} \times 100 & \text{if Total Income} > 0 \\ 0.0\% & \text{if Total Income} = 0 \end{cases}$$
- **Budget Utilisation (%):**
  $$\text{Utilisation (\%)} = \dfrac{\text{Actual Category Expense}}{\text{Category Budget}} \times 100$$
  - `< 80%`: On Track (`OK`)
  - `>= 80%` and `< 100%`: Warning Alert (`WARNING`)
  - `>= 100%`: Exceeded Alert (`EXCEEDED`)

---

## 6. Screenshots & Demonstration Results *(Placeholders)*

> Replace the placeholders below with actual screenshots captured during local execution.

- **[Screenshot 1 Placeholder]**: Main Dashboard showing Monthly KPI Cards, Category Donut Chart, and Income vs Expense Chart.
- **[Screenshot 2 Placeholder]**: Transactions Ledger with Add Form, Search/Filter Bar, and Edit/Delete Panel.
- **[Screenshot 3 Placeholder]**: Budget Planner displaying 80% Warning and 100% Exceeded Progress Bars.
- **[Screenshot 4 Placeholder]**: Analytics View showing Monthly Trend Line and Month-over-Month Comparison.
- **[Screenshot 5 Placeholder]**: Generated Monthly PDF Financial Statement opened in PDF Viewer.

---

## 7. Measured Test Results *(Summary Placeholder)*

Refer to [Testing_Documentation.md](Testing_Documentation.md) for the exact executed pytest suite output, syntax checks, and manual verification logs.

---

## 8. Limitations & Future Scope

- **Single-User Local Storage**: Currently uses local SQLite without user authentication.
- **Future API & Mobile Expansion**: Because `database.py` and `analytics.py` are decoupled from Streamlit, a **FastAPI** backend and **React / React Native** frontend can be layered on top without rewriting core business rules.
- **Additional Enhancements**: Recurring transactions automation, multi-currency conversion, and automated bank SMS/CSV statement import.
