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

# Design Palette: Clean Black & White UI + Vivid Chart Colors
COLORS = {
    "bg_primary": "#000000",
    "bg_secondary": "#0A0A0A",
    "bg_card": "#111111",
    "border": "#262626",
    "text_primary": "#FFFFFF",
    "text_secondary": "#A3A3A3",
    "accent_primary": "#FFFFFF",
    "accent_secondary": "#D4D4D4",
    "accent_blue": "#38BDF8",
    "chart_income": "#10B981",
    "chart_expense": "#3B82F6",
    "chart_violet": "#8B5CF6",
    "chart_amber": "#F59E0B",
    "chart_rose": "#F43F5E",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
}

CHART_PALETTE = [
    "#3B82F6",  # Blue
    "#10B981",  # Emerald
    "#8B5CF6",  # Violet
    "#F59E0B",  # Amber
    "#06B6D4",  # Cyan
    "#F43F5E",  # Rose
    "#EC4899",  # Pink
    "#84CC16",  # Lime
    "#6366F1",  # Indigo
]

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
