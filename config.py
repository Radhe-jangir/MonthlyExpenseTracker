"""
Central configuration and constants for SpendWise.
Keeping configuration separate makes it easy to adapt for future API/frontend clients.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "spendwise.db"
REPORT_OUTPUT_DIR = BASE_DIR / "report" / "generated"

APP_NAME = "SpendWise"
APP_TAGLINE = "Smart Monthly Expense Tracker & Personal Finance Analytics System"
APP_DISCLAIMER = (
    "Educational Prototype (BCA Academic Project) — Sample data is purely fictional. "
    "You can clear sample data and record your own personal amounts in INR (₹)."
)

CURRENCY_SYMBOL = "₹"

# Design Palette: Deep Navy + Restrained Purple/Blue Accents
COLORS = {
    "bg_primary": "#0B1120",
    "bg_secondary": "#111827",
    "bg_card": "#162033",
    "border": "#24324B",
    "text_primary": "#F1F5F9",
    "text_secondary": "#94A3B8",
    "accent_primary": "#6366F1",    # Indigo
    "accent_secondary": "#8B5CF6",  # Restrained Violet
    "accent_blue": "#38BDF8",       # Subtle Cyan/Blue
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
}

TRANSACTION_TYPES = ("expense", "income")

PAYMENT_METHODS = (
    "UPI",
    "Debit Card",
    "Credit Card",
    "Net Banking",
    "Cash",
    "Bank Transfer",
)

DEFAULT_CATEGORIES = [
    ("Food & Dining", "expense", "#6366F1"),
    ("Groceries", "expense", "#8B5CF6"),
    ("Rent & Housing", "expense", "#38BDF8"),
    ("Transport & Fuel", "expense", "#14B8A6"),
    ("Utilities & Bills", "expense", "#F59E0B"),
    ("Education & Books", "expense", "#EC4899"),
    ("Healthcare", "expense", "#EF4444"),
    ("Entertainment", "expense", "#A855F7"),
    ("Shopping", "expense", "#3B82F6"),
    ("Other Expense", "expense", "#64748B"),
    ("Salary / Stipend", "income", "#10B981"),
    ("Freelance", "income", "#22C55E"),
    ("Allowance / Gift", "income", "#06B6D4"),
    ("Other Income", "income", "#84CC16"),
]

BUDGET_WARNING_THRESHOLD = 80.0
BUDGET_EXCEEDED_THRESHOLD = 100.0
