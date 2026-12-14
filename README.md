# SpendWise — Smart Monthly Expense Tracker & Personal Finance Analytics System

> **Educational Prototype (BCA Computer Science Project)**  
> SpendWise is an independent academic prototype built for learning and demonstration. All built-in sample data is **fictional** and clearly labelled `[Sample]`. Currency is displayed in **INR (`₹`)**, and users can clear sample data at any time to record their own personal financial entries.

---

## Features

1. **Dashboard**: Selected-month KPIs (Income, Expenses, Net Balance, Savings Rate), inline Month Selector, quick transaction entry, expense breakdown donut chart, monthly income-vs-expense comparison chart, active budget alerts, recent transactions, and user-friendly empty states.
2. **Transactions Ledger**: Add, edit, delete, search, filter (month, type, category, payment method), and sort income and expense entries.
3. **Monthly Budgets**: Set or update per-category monthly spending limits with live actual spending, remaining balance, percentage utilised, Budget vs Actual chart, **80% Warning** alerts, and **100% Exceeded** alerts.
4. **Personal Finance Analytics**: Monthly spending trends (with average reference line), category-wise spending, income vs expenses, average expense metrics, highest spending category, cumulative daily spend, and interactive month-to-month comparison.
5. **Reports & Exports**: Downloadable UTF-8 CSV exports (selected month transactions, complete ledger, and monthly budget summary) and formatted A4 PDF monthly statements generated via **ReportLab** (containing selected month, income & expenses, net balance, savings rate, category summary, budget utilisation, and transaction ledger).
6. **Savings Goals**: Track target amounts, saved amounts, deadlines, and progress bars.

---

## Architecture & Folder Structure

The codebase follows a **layered, modular architecture** separating persistence, business calculations, reporting, and UI so a **FastAPI** backend and **React / React Native** frontend can be added later without rewriting core logic:

```text
SPENDWISE/
├── .streamlit/
│   └── config.toml                # Dark fintech theme defaults
├── data/                          # Auto-created SQLite database directory (spendwise.db)
├── report/
│   ├── Academic_Project_Report.md # BCA academic report draft
│   ├── Testing_Documentation.md   # Test strategy and verified test results
│   └── Viva_Preparation_Guide.md  # Architecture, DB, formulas, and viva Q&A
├── sql/
│   ├── schema.sql                 # Standalone SQLite DDL schema
│   └── queries.sql                # Reference SQL queries for reporting & viva
├── tests/
│   ├── test_spendwise.py          # Automated DB, business logic & export pytest suite
│   └── test_ui_smoke.py           # Streamlit AppTest UI & button verification suite
├── ui/
│   ├── __init__.py
│   ├── analytics_view.py          # Module 4: Analytics UI
│   ├── budgets.py                 # Module 3: Budgets UI
│   ├── dashboard.py               # Module 1: Dashboard UI
│   ├── goals_view.py              # Module 6: Savings Goals UI
│   ├── reports_view.py            # Module 5: Reports & Downloads UI
│   ├── styles.py                  # Dark navy fintech CSS & Plotly theming
│   └── transactions.py            # Module 2: Transactions CRUD UI
├── analytics.py                   # Pure Pandas/Python financial calculations
├── app.py                         # Streamlit entry point & sidebar navigation
├── config.py                      # Central constants, palette, default categories
├── database.py                    # Parameterized SQLite CRUD & sample seeder
├── reports.py                     # ReportLab PDF statement generator
├── requirements.txt               # Python dependencies
├── utils.py                       # Input validators, INR formatter, CSV helper
└── README.md
```

---

## Windows Execution Instructions (VS Code Terminal)

### Option A: Quick Start (If `.venv` Already Exists in This Folder)
1. Open `x:\projects\SPENDWISE` in **VS Code** (`File -> Open Folder...`).
2. Open the VS Code integrated PowerShell terminal (`Ctrl + ~` or `Terminal -> New Terminal`).
3. Activate the virtual environment:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
4. *(Optional)* Run the automated test suite:
   ```powershell
   pytest -v
   ```
5. Start the Streamlit web application:
   ```powershell
   streamlit run app.py
   ```
6. Open the URL shown in the terminal (by default `http://localhost:8501`) in your browser. Press `Ctrl + C` in the terminal when you want to stop the server.

### Option B: Fresh Setup on a New Windows PC
1. Ensure **Python 3.11+** is installed (`python --version`).
2. Open the `SPENDWISE` folder in **VS Code** and launch a **PowerShell** terminal (`Ctrl + ~`).
3. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(If PowerShell blocks script activation, run the following command once for the current terminal session, then re-run `.\.venv\Scripts\Activate.ps1`:)*
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ```
4. Install project dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
5. Verify tests pass:
   ```powershell
   pytest -v
   ```
6. Run the app:
   ```powershell
   streamlit run app.py
   ```

### Using Demo Data & Exporting Reports
- **Load Demo Data**: Click **Load Sample** in the sidebar (or **Load Fictional Demo Dataset** on the empty Dashboard) to populate 3 months of clearly labelled `[Sample]` INR transactions, budgets, and savings goals.
- **Start Clean**: Click **Clear Data** in the sidebar at any time to wipe sample data and enter your own amounts.
- **Download CSV / PDF**: Open the **Reports** module in the sidebar to download monthly/full CSV files or generate a formatted A4 PDF report for the selected reporting month.

### Windows Troubleshooting
- **Port 8501 already in use**: Run `streamlit run app.py --server.port 8502`.
- **`python` not recognized**: Try `py -m venv .venv` or select the Python interpreter in VS Code via `Ctrl+Shift+P` -> `Python: Select Interpreter`.
- **Low disk space on `C:` during `pip install`**: Redirect pip's temp directory to your workspace drive or pass `--no-cache-dir`:
  ```powershell
  pip install --no-cache-dir -r requirements.txt
  ```
