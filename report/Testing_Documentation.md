# Testing Documentation — SpendWise

**Project:** SpendWise – Smart Monthly Expense Tracker and Personal Finance Analytics System  
**Test Framework:** `pytest` + Python `py_compile` + Streamlit `AppTest` & Live Server Verification

---

## 1. Test Scope & Strategy

The automated and runtime verification suite validates:
1. **Syntax & Import Integrity**: All Python modules compile cleanly with `python -m py_compile`.
2. **Database Initialization & Constraints**: Automatic creation of SQLite tables (`categories`, `transactions`, `budgets`, `savings_goals`), default category seeding, primary keys, `NOT NULL`, and `CHECK (amount > 0)` constraints.
3. **Standalone SQL Verification**: `sql/schema.sql` and `sql/queries.sql` execute cleanly in SQLite.
4. **CRUD & Live Consistency**: Adding, editing, and deleting transactions updates dashboard KPIs, category breakdowns, and budget utilisation.
5. **Financial Formulas & Business Rules**:
   - `Net Balance = Total Income - Total Expenses`
   - `Savings Rate = (Net Balance / Total Income) * 100` with safe zero-income handling (`0.0%`, `has_income = False`)
   - Income strictly excluded from expense breakdowns and budget calculations
   - Budget alerts triggered at **80% (`WARNING`)** and **100% (`EXCEEDED`)**
6. **Boundary & Negative Cases**: Empty database state, zero/negative amounts, invalid ISO dates (`2026-02-30`), invalid months (`2026-13`), missing required text fields.
7. **Exports, Sample Data & UI Rendering**: UTF-8 CSV generation, valid ReportLab PDF generation (`%PDF-`), fictional sample dataset seeding, full data clearing, and Streamlit `AppTest` rendering across all 6 navigation pages.

---

## 2. Test Case Matrix

| Test ID | Test Case Name | Covered Requirement | Status |
| :--- | :--- | :--- | :--- |
| `TC-01` | `test_database_auto_initialisation` | Auto SQLite schema & default categories | PASSED |
| `TC-02` | `test_empty_database_state` | Empty DB safety (KPIs, charts, budgets, goals, PDF) | PASSED |
| `TC-03` | `test_add_edit_delete_transaction_updates_kpis` | Add, Edit, Delete CRUD + live KPI recalculation | PASSED |
| `TC-04` | `test_zero_income_and_income_not_counted_as_expense` | Zero-income savings rate & income exclusion | PASSED |
| `TC-05` | `test_month_filtering_and_comparison` | Monthly filtering & MoM delta | PASSED |
| `TC-06` | `test_budget_alerts_80_and_100_percent` | Budget utilisation & 80%/100% alerts | PASSED |
| `TC-07` | `test_budget_updates_when_transactions_edited_or_deleted` | Budget recalculation on transaction edit & delete | PASSED |
| `TC-08` | `test_validation_rejects_invalid_inputs` | Input validation (`inf`, `bool`, IDs, filters) & DB `CHECK` constraints | PASSED |
| `TC-09` | `test_category_crud_and_filtering` | Category creation, type filtering, and uniqueness | PASSED |
| `TC-10` | `test_transactions_filters_monthly_and_missing_id` | Month/type/category/method/search filters & missing IDs | PASSED |
| `TC-11` | `test_budget_crud_lifecycle` | Budget upsert (insert/update), fetch, and delete | PASSED |
| `TC-12` | `test_savings_goals_crud_lifecycle` | Savings goal create, fetch, update, delete & uniqueness | PASSED |
| `TC-13` | `test_sample_seeder_and_exports` | Fictional sample seeder, CSV, PDF, goals, clear | PASSED |
| `TC-14` | `test_inr_formatting` | INR currency formatting (`₹`) | PASSED |
| `TC-15` | `test_analytics_averages_trends_and_category_comparison` | Monthly trends, averages, top category, daily cumulative, category MoM | PASSED |
| `TC-16` | `test_pdf_and_csv_exports_contain_exact_monthly_figures` | PDF stream content & monthly/full CSV export validation | PASSED |
| `TC-17` | `test_streamlit_all_pages_and_buttons_work` | Streamlit `AppTest` across all 6 modules, buttons, and downloads | PASSED |

---

## 3. Executed Verification Results

### 3.1 Python Syntax Check (`py_compile`)
Command:
```powershell
.\.venv\Scripts\python.exe -m py_compile app.py config.py database.py analytics.py reports.py utils.py ui\__init__.py ui\styles.py ui\dashboard.py ui\transactions.py ui\budgets.py ui\analytics_view.py ui\reports_view.py ui\goals_view.py tests\test_spendwise.py tests\test_ui_smoke.py
```
Result: **Exited with code 0** (no syntax errors).

### 3.2 Automated Test Suite (`pytest -v`)
Command:
```powershell
.\.venv\Scripts\pytest.exe -v
```
Observed Output:
- **17 collected, 17 passed in 18.69s** (`tests/test_spendwise.py`: 16 passed, `tests/test_ui_smoke.py`: 1 passed).

### 3.3 SQL Schema & Query Verification
Executed `sql/schema.sql` and `sql/queries.sql` against SQLite `:memory:` via Python `sqlite3`:
- Result: `SQL_SCHEMA_AND_QUERIES_OK` (exit code 0).

### 3.4 Live Streamlit Server Health Check
Started `streamlit run app.py --server.port 8511 --server.headless true` and queried endpoints:
- `/_stcore/health` returned `ok` (HTTP 200).
- `/` returned HTTP 200.
