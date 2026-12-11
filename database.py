"""Database and validation helpers for the Student Expense Tracker."""

from contextlib import contextmanager
from datetime import datetime
import math
import os
import sqlite3

# Supported expense categories
CATEGORIES = ("Food", "Travel", "Shopping", "Education", "Others")

# Store the SQLite database file alongside the application code
DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "expenses.db")


@contextmanager
def get_connection(db_path=DEFAULT_DB_PATH):
    """Open a SQLite connection, yield it, and always close it cleanly."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path=DEFAULT_DB_PATH):
    """Create the expenses table if it does not already exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                expense_date TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def validate_expense_data(name, amount_input, category, date_text):
    """Validate and normalize user-entered expense fields.

    Returns a tuple: (clean_name, amount_float, category, clean_date).
    Raises ValueError with a helpful message when an input is invalid.
    """
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValueError("Please enter an expense name.")
    if len(clean_name) > 100:
        raise ValueError("Expense name must be 100 characters or fewer.")

    # Convert amount text or number into a valid positive float
    amount_str = str(amount_input).strip() if amount_input is not None else ""
    if not amount_str:
        raise ValueError("Please enter an amount.")
    try:
        amount_value = float(amount_str)
    except ValueError as exc:
        raise ValueError("Amount must be a valid number (for example: 12.50).") from exc

    if not math.isfinite(amount_value) or amount_value <= 0:
        raise ValueError("Amount must be greater than 0.")

    amount_value = round(amount_value, 2)
    if amount_value <= 0:
        raise ValueError("Amount must be at least 0.01.")

    if category not in CATEGORIES:
        raise ValueError(f"Please select a valid category: {', '.join(CATEGORIES)}.")

    clean_date = (date_text or "").strip()
    try:
        datetime.strptime(clean_date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("Please select a valid date (YYYY-MM-DD).") from exc

    return clean_name, amount_value, category, clean_date


def add_expense(name, amount, category, expense_date, db_path=DEFAULT_DB_PATH):
    """Validate and insert a new expense record, returning its row ID."""
    clean_name, clean_amount, clean_category, clean_date = validate_expense_data(
        name, amount, category, expense_date
    )

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO expenses (name, amount, category, expense_date)
            VALUES (?, ?, ?, ?)
            """,
            (clean_name, clean_amount, clean_category, clean_date),
        )
        conn.commit()
        return cursor.lastrowid


def get_all_expenses(db_path=DEFAULT_DB_PATH):
    """Return all saved expenses ordered from newest date to oldest."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, name, amount, category, expense_date
            FROM expenses
            ORDER BY expense_date DESC, id DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def delete_expense(expense_id, db_path=DEFAULT_DB_PATH):
    """Delete an expense by ID. Return True if a record was removed."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        conn.commit()
        return cursor.rowcount > 0


def get_summary_totals(db_path=DEFAULT_DB_PATH):
    """Return overall total spending and total number of recorded expenses."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                COALESCE(SUM(amount), 0.0) AS total_amount,
                COUNT(*) AS total_count
            FROM expenses
            """
        ).fetchone()
    return {
        "total_amount": round(float(row["total_amount"]), 2),
        "total_count": int(row["total_count"]),
    }


def get_category_summary(db_path=DEFAULT_DB_PATH):
    """Return category-wise totals and counts for every supported category."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                category,
                COALESCE(SUM(amount), 0.0) AS total_amount,
                COUNT(*) AS item_count
            FROM expenses
            GROUP BY category
            """
        ).fetchall()

    totals_by_category = {
        row["category"]: (round(float(row["total_amount"]), 2), int(row["item_count"]))
        for row in rows
    }

    summary = []
    for category in CATEGORIES:
        amount, count = totals_by_category.get(category, (0.0, 0))
        summary.append(
            {
                "category": category,
                "total_amount": amount,
                "count": count,
            }
        )
    return summary


def get_monthly_summary(db_path=DEFAULT_DB_PATH):
    """Return monthly spending totals ordered from most recent month to oldest."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                substr(expense_date, 1, 7) AS month,
                COALESCE(SUM(amount), 0.0) AS total_amount,
                COUNT(*) AS item_count
            FROM expenses
            GROUP BY substr(expense_date, 1, 7)
            ORDER BY month DESC
            """
        ).fetchall()

    return [
        {
            "month": row["month"],
            "total_amount": round(float(row["total_amount"]), 2),
            "count": int(row["item_count"]),
        }
        for row in rows
    ]
