"""
Utility and validation helpers for SpendWise.
Includes input validation, INR currency formatting, date helpers, and CSV conversion.
"""

from datetime import date, datetime
import io
import math
import pandas as pd

from config import CURRENCY_SYMBOL, TRANSACTION_TYPES


class ValidationError(ValueError):
    """Raised when user or API input fails business validation rules."""


def format_inr(amount: float | int | None, include_decimals: bool = True) -> str:
    """
    Format a numeric amount in Indian Rupee (INR) notation, e.g., ₹1,23,456.00.
    Handles negative amounts and None safely.
    """
    if amount is None or pd.isna(amount):
        amount = 0.0

    value = float(amount)
    sign = "-" if value < 0 else ""
    abs_val = abs(value)

    if include_decimals:
        formatted_num = f"{abs_val:.2f}"
        integer_part, decimal_part = formatted_num.split(".")
    else:
        integer_part = f"{round(abs_val)}"
        decimal_part = ""

    if len(integer_part) > 3:
        last_three = integer_part[-3:]
        remaining = integer_part[:-3]
        groups = []
        while len(remaining) > 2:
            groups.append(remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.append(remaining)
        groups.reverse()
        indian_int = ",".join(groups) + "," + last_three
    else:
        indian_int = integer_part

    if include_decimals:
        return f"{sign}{CURRENCY_SYMBOL}{indian_int}.{decimal_part}"
    return f"{sign}{CURRENCY_SYMBOL}{indian_int}"


def validate_iso_date(date_value: str | date | datetime) -> str:
    """Validate and normalize a date into ISO YYYY-MM-DD format."""
    if isinstance(date_value, datetime):
        return date_value.date().isoformat()
    if isinstance(date_value, date):
        return date_value.isoformat()
    if not isinstance(date_value, str) or not date_value.strip():
        raise ValidationError("Date is required and must be in YYYY-MM-DD format.")

    cleaned = date_value.strip()
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
        return parsed.isoformat()
    except ValueError as exc:
        raise ValidationError("Invalid date. Please use valid YYYY-MM-DD format.") from exc


def validate_iso_month(month_value: str) -> str:
    """Validate and normalize a month string into ISO YYYY-MM format."""
    if not isinstance(month_value, str) or not month_value.strip():
        raise ValidationError("Month is required and must be in YYYY-MM format.")

    cleaned = month_value.strip()
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m")
        return parsed.strftime("%Y-%m")
    except ValueError as exc:
        raise ValidationError("Invalid month. Please use valid YYYY-MM format.") from exc


def validate_positive_amount(amount: float | int | str, field_name: str = "Amount") -> float:
    """Validate that an amount is numeric, finite, and strictly greater than zero."""
    if isinstance(amount, bool) or amount is None or (isinstance(amount, str) and not amount.strip()):
        raise ValidationError(f"{field_name} is required.")
    try:
        numeric = float(amount)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc

    if not math.isfinite(numeric) or numeric <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return round(numeric, 2)


def validate_non_negative_amount(amount: float | int | str, field_name: str = "Amount") -> float:
    """Validate that an amount is numeric, finite, and >= 0 (used for current saved amount)."""
    if isinstance(amount, bool) or amount is None or (isinstance(amount, str) and not amount.strip()):
        raise ValidationError(f"{field_name} is required.")
    try:
        numeric = float(amount)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc

    if not math.isfinite(numeric) or numeric < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return round(numeric, 2)


def validate_positive_id(record_id: int | str, field_name: str = "ID") -> int:
    """Validate that a database record ID is a positive integer."""
    if isinstance(record_id, bool) or record_id is None:
        raise ValidationError(f"{field_name} must be a positive integer.")
    try:
        parsed = int(record_id)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a positive integer.") from exc
    if parsed <= 0 or str(parsed) != str(record_id).strip():
        raise ValidationError(f"{field_name} must be a positive integer.")
    return parsed


def validate_required_text(value: str | None, field_name: str) -> str:
    """Validate that a required string field is non-empty after stripping whitespace."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} is required.")
    return value.strip()


def validate_transaction_payload(
    txn_date: str | date | datetime,
    txn_type: str,
    category: str,
    amount: float | int | str,
    payment_method: str,
    description: str = "",
) -> dict:
    """Validate and normalize all fields of a transaction record."""
    normalized_date = validate_iso_date(txn_date)
    normalized_type = validate_required_text(txn_type, "Transaction type").lower()
    if normalized_type not in TRANSACTION_TYPES:
        raise ValidationError(f"Transaction type must be one of: {', '.join(TRANSACTION_TYPES)}.")

    normalized_category = validate_required_text(category, "Category")
    normalized_amount = validate_positive_amount(amount, "Amount")
    normalized_method = validate_required_text(payment_method, "Payment method")
    normalized_description = description.strip() if isinstance(description, str) else str(description or "").strip()

    return {
        "date": normalized_date,
        "type": normalized_type,
        "category": normalized_category,
        "amount": normalized_amount,
        "payment_method": normalized_method,
        "description": normalized_description,
    }


def format_month_label(month_str: str) -> str:
    """Convert 'YYYY-MM' into human-readable label like 'December 2026'."""
    try:
        dt = datetime.strptime(month_str, "%Y-%m")
        return dt.strftime("%B %Y")
    except ValueError:
        return month_str


def current_month_str() -> str:
    """Return current local month in YYYY-MM format."""
    return date.today().strftime("%Y-%m")


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame into UTF-8 CSV bytes for download."""
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")
