"""Automated tests for database logic and Tkinter GUI of Student Expense Tracker."""

import os
import tempfile
import tkinter as tk
import unittest

import database
from main import StudentExpenseTrackerApp


class TestDatabaseModule(unittest.TestCase):
    """Test SQLite operations and input validation."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_expenses.db")
        database.init_db(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_and_fetch_expenses(self):
        first_id = database.add_expense(
            "Lunch Box", "12.50", "Food", "2026-12-01", db_path=self.db_path
        )
        second_id = database.add_expense(
            "Bus Pass", 30, "Travel", "2026-12-10", db_path=self.db_path
        )

        self.assertGreater(first_id, 0)
        self.assertGreater(second_id, first_id)

        expenses = database.get_all_expenses(self.db_path)
        self.assertEqual(len(expenses), 2)
        # Ordered newest date first
        self.assertEqual(expenses[0]["name"], "Bus Pass")
        self.assertEqual(expenses[0]["amount"], 30.0)
        self.assertEqual(expenses[1]["name"], "Lunch Box")

    def test_validation_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            database.add_expense("   ", "10", "Food", "2026-12-01", db_path=self.db_path)

        with self.assertRaises(ValueError):
            database.add_expense("Coffee", "abc", "Food", "2026-12-01", db_path=self.db_path)

        with self.assertRaises(ValueError):
            database.add_expense("Coffee", "-5", "Food", "2026-12-01", db_path=self.db_path)

        with self.assertRaises(ValueError):
            database.add_expense("Coffee", "0", "Food", "2026-12-01", db_path=self.db_path)

        with self.assertRaises(ValueError):
            database.add_expense("Coffee", "nan", "Food", "2026-12-01", db_path=self.db_path)

        with self.assertRaises(ValueError):
            database.add_expense("Coffee", "5", "InvalidCat", "2026-12-01", db_path=self.db_path)

        with self.assertRaises(ValueError):
            database.add_expense("Coffee", "5", "Food", "2026-02-30", db_path=self.db_path)

    def test_summaries_and_delete(self):
        id_1 = database.add_expense("Notebook", "8.25", "Education", "2026-11-15", self.db_path)
        database.add_expense("Dinner", "15.75", "Food", "2026-12-02", self.db_path)
        database.add_expense("Snacks", "4.00", "Food", "2026-12-03", self.db_path)

        totals = database.get_summary_totals(self.db_path)
        self.assertEqual(totals["total_count"], 3)
        self.assertAlmostEqual(totals["total_amount"], 28.00)

        categories = {row["category"]: row for row in database.get_category_summary(self.db_path)}
        self.assertAlmostEqual(categories["Food"]["total_amount"], 19.75)
        self.assertEqual(categories["Food"]["count"], 2)
        self.assertAlmostEqual(categories["Education"]["total_amount"], 8.25)
        self.assertAlmostEqual(categories["Travel"]["total_amount"], 0.0)

        monthly = database.get_monthly_summary(self.db_path)
        self.assertEqual(monthly[0]["month"], "2026-12")
        self.assertAlmostEqual(monthly[0]["total_amount"], 19.75)
        self.assertEqual(monthly[1]["month"], "2026-11")
        self.assertAlmostEqual(monthly[1]["total_amount"], 8.25)

        self.assertTrue(database.delete_expense(id_1, self.db_path))
        self.assertFalse(database.delete_expense(id_1, self.db_path))

        updated_totals = database.get_summary_totals(self.db_path)
        self.assertEqual(updated_totals["total_count"], 2)
        self.assertAlmostEqual(updated_totals["total_amount"], 19.75)


class TestTkinterApp(unittest.TestCase):
    """Test GUI workflows, navigation, validation, and persistence."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "gui_expenses.db")
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = StudentExpenseTrackerApp(self.root, db_path=self.db_path)

    def tearDown(self):
        if self.root is not None:
            self.root.destroy()
        self.temp_dir.cleanup()

    def test_full_gui_workflow_and_persistence(self):
        # Initial Home Page state
        self.assertEqual(self.app.home_total_label.cget("text"), "$0.00")
        self.assertEqual(self.app.home_count_label.cget("text"), "0")

        # Switch to Add Expense and verify invalid input does not save
        self.app.show_page("add")
        self.app.name_var.set("")
        self.app.amount_var.set("10")
        self.assertIsNone(self.app.handle_add_expense(show_dialogs=False))

        # Test dynamic day clamping for February
        self.app.year_var.set("2026")
        self.app.month_var.set("02")
        self.app.day_var.set("31")
        self.app._update_day_choices()
        self.assertEqual(self.app.day_var.get(), "28")

        # Add two valid expenses through form state
        self.app.name_var.set("Textbooks")
        self.app.amount_var.set("45.50")
        self.app.category_var.set("Education")
        self.app.year_var.set("2026")
        self.app.month_var.set("12")
        self.app._update_day_choices()
        self.app.day_var.set("05")
        first_id = self.app.handle_add_expense(show_dialogs=False)
        self.assertIsNotNone(first_id)

        self.app.name_var.set("Campus Cafe")
        self.app.amount_var.set("9.50")
        self.app.category_var.set("Food")
        self.app.year_var.set("2026")
        self.app.month_var.set("11")
        self.app._update_day_choices()
        self.app.day_var.set("20")
        second_id = self.app.handle_add_expense(show_dialogs=False)
        self.assertIsNotNone(second_id)

        # Verify Home Page stats updated
        self.app.show_page("home")
        self.assertEqual(self.app.home_total_label.cget("text"), "$55.00")
        self.assertEqual(self.app.home_count_label.cget("text"), "2")

        # Verify View Expenses table contents
        self.app.show_page("view")
        rows = self.app.expenses_tree.get_children()
        self.assertEqual(len(rows), 2)
        first_row = self.app.expenses_tree.item(rows[0], "values")
        self.assertEqual(first_row[0], "Textbooks")
        self.assertEqual(first_row[1], "$45.50")
        self.assertEqual(first_row[2], "Education")
        self.assertEqual(first_row[3], "2026-12-05")

        # Verify Expense Summary page values
        self.app.show_page("summary")
        self.assertEqual(self.app.summary_total_label.cget("text"), "$55.00 (2 expenses)")
        category_rows = [
            self.app.category_tree.item(iid, "values")
            for iid in self.app.category_tree.get_children()
        ]
        self.assertEqual(len(category_rows), len(database.CATEGORIES))
        monthly_rows = [
            self.app.monthly_tree.item(iid, "values")
            for iid in self.app.monthly_tree.get_children()
        ]
        self.assertEqual(len(monthly_rows), 2)

        # Verify Delete with no selection returns False safely
        self.app.show_page("view")
        self.app.expenses_tree.selection_remove(self.app.expenses_tree.selection())
        self.assertFalse(self.app.handle_delete_expense(confirm=False, show_dialogs=False))

        # Select second expense and delete it
        self.app.expenses_tree.selection_set(str(second_id))
        self.assertTrue(self.app.handle_delete_expense(confirm=False, show_dialogs=False))
        self.assertEqual(self.app.home_total_label.cget("text"), "$45.50")
        self.assertEqual(self.app.home_count_label.cget("text"), "1")

        # Verify navigation buttons and Clear Form button work via Tkinter invoke()
        self.app.nav_buttons["add"].invoke()
        self.assertEqual(self.app.current_page, "add")
        self.app.name_var.set("Temp Item")
        self.app.amount_var.set("5.00")
        self.app.clear_add_form()
        self.assertEqual(self.app.name_var.get(), "")
        self.assertEqual(self.app.amount_var.get(), "")

        self.app.nav_buttons["view"].invoke()
        self.assertEqual(self.app.current_page, "view")
        self.app.nav_buttons["summary"].invoke()
        self.assertEqual(self.app.current_page, "summary")
        self.app.nav_buttons["home"].invoke()
        self.assertEqual(self.app.current_page, "home")
        self.root.update_idletasks()

        # Close app and reopen with the same SQLite database to confirm persistence
        self.root.destroy()
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = StudentExpenseTrackerApp(self.root, db_path=self.db_path)
        self.assertEqual(self.app.home_total_label.cget("text"), "$45.50")
        self.assertEqual(self.app.home_count_label.cget("text"), "1")


if __name__ == "__main__":
    unittest.main()
