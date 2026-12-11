# Student Expense Tracker

A clean, beginner-friendly desktop application built with **Python**, **Tkinter**, and **SQLite** to help students record, manage, and track their daily expenses.

## Features

- **Home Page**
  - Displays the **Student Expense Tracker** title.
  - Shows your **Total Expenses** and **Recorded Expenses** count.
  - Provides quick-action buttons to jump to any section.
- **Add Expense**
  - Enter an expense name and amount.
  - Choose a category (`Food`, `Travel`, `Shopping`, `Education`, `Others`).
  - Pick a valid date using Year, Month, and Day dropdowns (with a **Today** shortcut).
  - Validates inputs and shows clear messages for missing or invalid values.
- **View Expenses**
  - Displays all saved expenses in a scrollable table (`Expense Name`, `Amount`, `Category`, `Date`).
  - Allows selecting and deleting an expense with a confirmation prompt.
- **Expense Summary**
  - Shows total spending and expense count.
  - Displays **Category-Wise Expenses** across all five categories.
  - Displays **Monthly Spending** grouped by month.
- **Persistent SQLite Storage**
  - Automatically creates and updates `expenses.db` in the project folder so records stay saved after closing the application.

## Project Structure

- `main.py` — Tkinter graphical user interface and navigation logic.
- `database.py` — SQLite connection, table setup, input validation, and query functions.
- `test_app.py` — Automated unit and GUI tests using Python's `unittest`.
- `expenses.db` — SQLite database file (created automatically on first run).

## Requirements

- Python 3.8 or newer (uses only Python's built-in `tkinter`, `sqlite3`, `datetime`, and `calendar` modules — no external packages required).

## How to Run the Application

1. Open a terminal in the project folder (`d:\ai\python\student_expense_tracker`).
2. Start the app with:

```bash
python main.py
```

## How to Run the Tests

Run the automated test suite with:

```bash
python -m unittest test_app.py -v
```
