"""
Central configuration, design tokens (dark & light themes), and domain constants for SpendWise.
Keeping configuration separate makes it easy to adapt for future API/frontend clients.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "spendwise.db"
REPORT_OUTPUT_DIR = BASE_DIR / "report" / "generated"

APP_NAME = "SpendWise"
APP_TAGLINE = "Spend Smart. Save Better. Live Better."
APP_SUBTITLE = "Smart Monthly Expense Tracker & Personal Finance Analytics System"
APP_DISCLAIMER = (
    "Educational Prototype (BCA Academic Project) — Sample data is purely fictional. "
    "You can clear sample data and record your own personal amounts in INR (₹)."
)

CURRENCY_SYMBOL = "₹"

DARK_THEME = {
    "mode": "dark",
    "bg_primary": "#0B0D12",
    "bg_secondary": "#12151D",
    "bg_card": "#171B26",
    "bg_elevated": "#1E2433",
    "border": "#252B3B",
    "border_strong": "#343D54",
    "text_primary": "#F8FAFC",
    "text_secondary": "#94A3B8",
    "accent_primary": "#8B7CFF",
    "accent_primary_hover": "#7A68FA",
    "accent_secondary": "#36CFC9",
    "accent_blue": "#38BDF8",
    "success": "#22C55E",
    "warning": "#F59E0B",
    "danger": "#F87171",
    "chart_income": "#22C55E",
    "chart_expense": "#8B7CFF",
    "chart_teal": "#36CFC9",
    "chart_amber": "#F59E0B",
    "chart_rose": "#F87171",
    "chart_grid": "#212738",
    "nav_glass": "rgba(11, 13, 18, 0.84)",
    "shadow": "0 8px 24px rgba(0, 0, 0, 0.32)",
}

LIGHT_THEME = {
    "mode": "light",
    "bg_primary": "#F8FAFC",
    "bg_secondary": "#FFFFFF",
    "bg_card": "#FFFFFF",
    "bg_elevated": "#F1F5F9",
    "border": "#E2E8F0",
    "border_strong": "#CBD5E1",
    "text_primary": "#0F172A",
    "text_secondary": "#475569",
    "accent_primary": "#6D5DF6",
    "accent_primary_hover": "#5B4AE6",
    "accent_secondary": "#0D9488",
    "accent_blue": "#0284C7",
    "success": "#16A34A",
    "warning": "#D97706",
    "danger": "#DC2626",
    "chart_income": "#16A34A",
    "chart_expense": "#6D5DF6",
    "chart_teal": "#0D9488",
    "chart_amber": "#D97706",
    "chart_rose": "#DC2626",
    "chart_grid": "#E2E8F0",
    "nav_glass": "rgba(248, 250, 252, 0.88)",
    "shadow": "0 4px 16px rgba(15, 23, 42, 0.06)",
}

# Default export kept for backward compatibility
COLORS = DARK_THEME

CHART_PALETTE = [
    "#8B7CFF",  # Violet
    "#36CFC9",  # Teal
    "#22C55E",  # Emerald
    "#38BDF8",  # Sky
    "#F59E0B",  # Amber
    "#F87171",  # Coral Red
    "#EC4899",  # Pink
    "#84CC16",  # Lime
    "#6366F1",  # Indigo
]


def get_theme_palette(theme_mode: str = "dark") -> dict:
    """Return the active theme color token dictionary ('dark' or 'light')."""
    return LIGHT_THEME if theme_mode == "light" else DARK_THEME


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
    ("Food & Dining", "expense", "#8B7CFF"),
    ("Groceries", "expense", "#36CFC9"),
    ("Rent & Housing", "expense", "#38BDF8"),
    ("Transport & Fuel", "expense", "#14B8A6"),
    ("Utilities & Bills", "expense", "#F59E0B"),
    ("Education & Books", "expense", "#EC4899"),
    ("Healthcare", "expense", "#F87171"),
    ("Entertainment", "expense", "#A855F7"),
    ("Shopping", "expense", "#3B82F6"),
    ("Other Expense", "expense", "#64748B"),
    ("Salary / Stipend", "income", "#22C55E"),
    ("Freelance", "income", "#10B981"),
    ("Allowance / Gift", "income", "#06B6D4"),
    ("Other Income", "income", "#84CC16"),
]

BUDGET_WARNING_THRESHOLD = 80.0
BUDGET_EXCEEDED_THRESHOLD = 100.0
