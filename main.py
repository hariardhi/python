"""Student Expense Tracker - Tkinter GUI application."""

import calendar
from datetime import date, datetime
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

import database

# Blue and white color palette for a clean, modern look
COLORS = {
    "bg": "#F3F7FC",          # Light ice-blue window background
    "surface": "#FFFFFF",     # Crisp white cards
    "primary": "#2563EB",     # Main blue accent
    "primary_dark": "#1D4ED8",
    "primary_soft": "#DBEAFE",
    "primary_tint": "#EFF6FF",
    "border": "#CBD5E1",
    "text": "#1E293B",        # Dark slate for high readability
    "muted": "#64748B",       # Muted gray-blue for secondary text
    "danger": "#DC2626",      # Red for delete actions
    "danger_dark": "#B91C1C",
}


def format_currency(amount):
    """Format a numeric amount as a dollar string."""
    return f"${amount:,.2f}"


def format_month_label(month_str):
    """Convert 'YYYY-MM' into a readable label like 'Dec 2026 (2026-12)'."""
    try:
        parsed = datetime.strptime(month_str, "%Y-%m")
        return f"{parsed.strftime('%b %Y')} ({month_str})"
    except ValueError:
        return month_str


def create_card(parent, padx=24, pady=20):
    """Create a white card frame with a subtle border."""
    card = tk.Frame(
        parent,
        bg=COLORS["surface"],
        highlightbackground=COLORS["border"],
        highlightthickness=1,
        padx=padx,
        pady=pady,
    )
    return card


class StudentExpenseTrackerApp:
    """Main Tkinter application controller for Student Expense Tracker."""

    def __init__(self, root, db_path=database.DEFAULT_DB_PATH):
        self.root = root
        self.db_path = db_path

        # Ensure the SQLite table exists before loading any data
        database.init_db(self.db_path)

        self.root.title("Student Expense Tracker")
        self.root.geometry("920x620")
        self.root.minsize(800, 540)
        self.root.configure(bg=COLORS["bg"])

        self.nav_buttons = {}
        self.pages = {}
        self.current_page = None

        self._configure_styles()
        self._build_layout()
        self.show_page("home")

    def _configure_styles(self):
        """Configure ttk widget themes and colors."""
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(
            "App.TCombobox",
            fieldbackground=COLORS["surface"],
            background=COLORS["primary_soft"],
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            padding=6,
        )

        # Clean blue header styling for all tables
        style.configure(
            "Expense.Treeview",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            fieldbackground=COLORS["surface"],
            rowheight=32,
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        style.configure(
            "Expense.Treeview.Heading",
            background=COLORS["primary"],
            foreground=COLORS["surface"],
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=(8, 8),
        )
        style.map(
            "Expense.Treeview.Heading",
            background=[("active", COLORS["primary_dark"])],
        )
        style.map(
            "Expense.Treeview",
            background=[("selected", COLORS["primary_soft"])],
            foreground=[("selected", COLORS["text"])],
        )

    def _build_layout(self):
        """Build the top header bar, navigation bar, and page container."""
        # Top blue banner with title and navigation buttons
        header = tk.Frame(self.root, bg=COLORS["primary"], padx=24, pady=16)
        header.pack(fill="x")

        title_box = tk.Frame(header, bg=COLORS["primary"])
        title_box.pack(side="left")

        tk.Label(
            title_box,
            text="Student Expense Tracker",
            font=("Segoe UI", 18, "bold"),
            bg=COLORS["primary"],
            fg=COLORS["surface"],
        ).pack(anchor="w")

        tk.Label(
            title_box,
            text="Record, manage, and track your daily student expenses",
            font=("Segoe UI", 9),
            bg=COLORS["primary"],
            fg=COLORS["primary_soft"],
        ).pack(anchor="w")

        nav_frame = tk.Frame(header, bg=COLORS["primary"])
        nav_frame.pack(side="right", pady=4)

        nav_items = [
            ("home", "Home"),
            ("add", "Add Expense"),
            ("view", "View Expenses"),
            ("summary", "Expense Summary"),
        ]
        for key, label in nav_items:
            btn = tk.Button(
                nav_frame,
                text=label,
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                cursor="hand2",
                padx=14,
                pady=7,
                bd=0,
                command=lambda page_key=key: self.show_page(page_key),
            )
            btn.pack(side="left", padx=(8, 0))
            self.nav_buttons[key] = btn

        # Main content area where pages are stacked
        self.content_container = tk.Frame(self.root, bg=COLORS["bg"], padx=24, pady=20)
        self.content_container.pack(fill="both", expand=True)
        self.content_container.grid_rowconfigure(0, weight=1)
        self.content_container.grid_columnconfigure(0, weight=1)

        self.pages["home"] = self._build_home_page(self.content_container)
        self.pages["add"] = self._build_add_expense_page(self.content_container)
        self.pages["view"] = self._build_view_expenses_page(self.content_container)
        self.pages["summary"] = self._build_summary_page(self.content_container)

        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

    def show_page(self, page_key):
        """Switch to a page, update navigation styles, and refresh page data."""
        self.current_page = page_key

        for key, btn in self.nav_buttons.items():
            if key == page_key:
                btn.configure(
                    bg=COLORS["surface"],
                    fg=COLORS["primary"],
                    activebackground=COLORS["primary_tint"],
                    activeforeground=COLORS["primary_dark"],
                )
            else:
                btn.configure(
                    bg=COLORS["primary_dark"],
                    fg=COLORS["surface"],
                    activebackground=COLORS["surface"],
                    activeforeground=COLORS["primary"],
                )

        if page_key == "home":
            self.refresh_home_page()
        elif page_key == "view":
            self.refresh_view_expenses_page()
        elif page_key == "summary":
            self.refresh_summary_page()

        self.pages[page_key].tkraise()

    # ------------------------------------------------------------------
    # 1. Home Page
    # ------------------------------------------------------------------
    def _build_home_page(self, parent):
        """Create the Home Page showing overview stats and quick actions."""
        page = tk.Frame(parent, bg=COLORS["bg"])

        # Welcome banner card
        hero_card = create_card(page, padx=24, pady=20)
        hero_card.pack(fill="x", pady=(0, 16))

        tk.Label(
            hero_card,
            text="Welcome to Student Expense Tracker",
            font=("Segoe UI", 16, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).pack(anchor="w")

        tk.Label(
            hero_card,
            text=(
                "Keep track of your daily food, travel, shopping, education, and "
                "other expenses in one simple place."
            ),
            font=("Segoe UI", 10),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            pady=4,
        ).pack(anchor="w")

        # Stat cards row (Total Expenses & Number of Recorded Expenses)
        stats_row = tk.Frame(page, bg=COLORS["bg"])
        stats_row.pack(fill="x", pady=(0, 16))
        stats_row.grid_columnconfigure(0, weight=1)
        stats_row.grid_columnconfigure(1, weight=1)

        total_card = create_card(stats_row, padx=24, pady=22)
        total_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tk.Label(
            total_card,
            text="Total Expenses",
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        ).pack(anchor="w")

        self.home_total_label = tk.Label(
            total_card,
            text="$0.00",
            font=("Segoe UI", 26, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["primary"],
            pady=6,
        )
        self.home_total_label.pack(anchor="w")

        tk.Label(
            total_card,
            text="Combined spending across all recorded entries",
            font=("Segoe UI", 9),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        ).pack(anchor="w")

        count_card = create_card(stats_row, padx=24, pady=22)
        count_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        tk.Label(
            count_card,
            text="Recorded Expenses",
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        ).pack(anchor="w")

        self.home_count_label = tk.Label(
            count_card,
            text="0",
            font=("Segoe UI", 26, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["primary"],
            pady=6,
        )
        self.home_count_label.pack(anchor="w")

        tk.Label(
            count_card,
            text="Total number of saved expense records",
            font=("Segoe UI", 9),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        ).pack(anchor="w")

        # Quick Actions card
        actions_card = create_card(page, padx=24, pady=20)
        actions_card.pack(fill="x")

        tk.Label(
            actions_card,
            text="Quick Actions",
            font=("Segoe UI", 12, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).pack(anchor="w", pady=(0, 12))

        btn_row = tk.Frame(actions_card, bg=COLORS["surface"])
        btn_row.pack(fill="x")

        self._make_primary_button(
            btn_row,
            text="+ Add New Expense",
            command=lambda: self.show_page("add"),
        ).pack(side="left", padx=(0, 10))

        self._make_secondary_button(
            btn_row,
            text="View All Expenses",
            command=lambda: self.show_page("view"),
        ).pack(side="left", padx=(0, 10))

        self._make_secondary_button(
            btn_row,
            text="View Expense Summary",
            command=lambda: self.show_page("summary"),
        ).pack(side="left")

        return page

    def refresh_home_page(self):
        """Reload total expenses and record count from SQLite."""
        totals = database.get_summary_totals(self.db_path)
        self.home_total_label.config(text=format_currency(totals["total_amount"]))
        self.home_count_label.config(text=str(totals["total_count"]))

    # ------------------------------------------------------------------
    # 2. Add Expense Page
    # ------------------------------------------------------------------
    def _build_add_expense_page(self, parent):
        """Create the Add Expense form with validation and date picker."""
        page = tk.Frame(parent, bg=COLORS["bg"])

        form_card = create_card(page, padx=32, pady=26)
        form_card.pack(fill="both", expand=True)

        tk.Label(
            form_card,
            text="Add New Expense",
            font=("Segoe UI", 15, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).pack(anchor="w")

        tk.Label(
            form_card,
            text="Fill in the details below and click Add Expense to save it.",
            font=("Segoe UI", 9),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        ).pack(anchor="w", pady=(2, 18))

        fields_frame = tk.Frame(form_card, bg=COLORS["surface"])
        fields_frame.pack(fill="x")
        fields_frame.grid_columnconfigure(1, weight=1)

        # Expense Name
        tk.Label(
            fields_frame,
            text="Expense Name:",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).grid(row=0, column=0, sticky="w", pady=10, padx=(0, 16))

        self.name_var = tk.StringVar()
        self.name_entry = tk.Entry(
            fields_frame,
            textvariable=self.name_var,
            font=("Segoe UI", 11),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightcolor=COLORS["primary"],
            highlightbackground=COLORS["border"],
        )
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=10, ipady=6)

        # Amount
        tk.Label(
            fields_frame,
            text="Amount ($):",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).grid(row=1, column=0, sticky="w", pady=10, padx=(0, 16))

        self.amount_var = tk.StringVar()
        self.amount_entry = tk.Entry(
            fields_frame,
            textvariable=self.amount_var,
            font=("Segoe UI", 11),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightcolor=COLORS["primary"],
            highlightbackground=COLORS["border"],
        )
        self.amount_entry.grid(row=1, column=1, sticky="ew", pady=10, ipady=6)

        # Category
        tk.Label(
            fields_frame,
            text="Category:",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).grid(row=2, column=0, sticky="w", pady=10, padx=(0, 16))

        self.category_var = tk.StringVar(value=database.CATEGORIES[0])
        self.category_combo = ttk.Combobox(
            fields_frame,
            textvariable=self.category_var,
            values=database.CATEGORIES,
            state="readonly",
            style="App.TCombobox",
            font=("Segoe UI", 10),
        )
        self.category_combo.grid(row=2, column=1, sticky="ew", pady=10)

        # Date selector (Year / Month / Day dropdowns + Today button)
        tk.Label(
            fields_frame,
            text="Date:",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).grid(row=3, column=0, sticky="w", pady=10, padx=(0, 16))

        date_frame = tk.Frame(fields_frame, bg=COLORS["surface"])
        date_frame.grid(row=3, column=1, sticky="w", pady=10)

        today = date.today()
        years = [str(y) for y in range(today.year - 5, today.year + 2)]
        months = [f"{m:02d}" for m in range(1, 13)]

        self.year_var = tk.StringVar(value=str(today.year))
        self.month_var = tk.StringVar(value=f"{today.month:02d}")
        self.day_var = tk.StringVar(value=f"{today.day:02d}")

        self.year_combo = ttk.Combobox(
            date_frame,
            textvariable=self.year_var,
            values=years,
            state="readonly",
            width=6,
            style="App.TCombobox",
            font=("Segoe UI", 10),
        )
        self.year_combo.pack(side="left", padx=(0, 6))
        self.year_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_day_choices())

        self.month_combo = ttk.Combobox(
            date_frame,
            textvariable=self.month_var,
            values=months,
            state="readonly",
            width=4,
            style="App.TCombobox",
            font=("Segoe UI", 10),
        )
        self.month_combo.pack(side="left", padx=(0, 6))
        self.month_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_day_choices())

        self.day_combo = ttk.Combobox(
            date_frame,
            textvariable=self.day_var,
            state="readonly",
            width=4,
            style="App.TCombobox",
            font=("Segoe UI", 10),
        )
        self.day_combo.pack(side="left", padx=(0, 10))
        self._update_day_choices()

        self._make_secondary_button(
            date_frame,
            text="Today",
            command=self._set_date_today,
        ).pack(side="left")

        # Form action buttons
        button_row = tk.Frame(form_card, bg=COLORS["surface"])
        button_row.pack(anchor="w", pady=(22, 0))

        self.add_button = self._make_primary_button(
            button_row,
            text="Add Expense",
            command=self.handle_add_expense,
        )
        self.add_button.pack(side="left", padx=(0, 10))

        self._make_secondary_button(
            button_row,
            text="Clear Form",
            command=self.clear_add_form,
        ).pack(side="left")

        return page

    def _update_day_choices(self):
        """Adjust available day numbers based on the selected year and month."""
        try:
            year = int(self.year_var.get())
            month = int(self.month_var.get())
            max_day = calendar.monthrange(year, month)[1]
        except ValueError:
            max_day = 31

        days = [f"{d:02d}" for d in range(1, max_day + 1)]
        self.day_combo["values"] = days

        try:
            current_day = int(self.day_var.get())
        except ValueError:
            current_day = 1

        if current_day > max_day:
            self.day_var.set(f"{max_day:02d}")
        elif current_day < 1:
            self.day_var.set("01")

    def _set_date_today(self):
        """Reset the date dropdowns to today's date."""
        today = date.today()
        self.year_var.set(str(today.year))
        self.month_var.set(f"{today.month:02d}")
        self._update_day_choices()
        self.day_var.set(f"{today.day:02d}")

    def get_selected_date(self):
        """Return the selected date formatted as YYYY-MM-DD."""
        return f"{self.year_var.get()}-{self.month_var.get()}-{self.day_var.get()}"

    def clear_add_form(self):
        """Reset the Add Expense form fields to default values."""
        self.name_var.set("")
        self.amount_var.set("")
        self.category_var.set(database.CATEGORIES[0])
        self._set_date_today()

    def handle_add_expense(self, show_dialogs=True):
        """Validate inputs, save a new expense to SQLite, and update UI."""
        name = self.name_var.get()
        amount = self.amount_var.get()
        category = self.category_var.get()
        expense_date = self.get_selected_date()

        try:
            expense_id = database.add_expense(
                name=name,
                amount=amount,
                category=category,
                expense_date=expense_date,
                db_path=self.db_path,
            )
        except ValueError as err:
            if show_dialogs:
                messagebox.showerror("Invalid Input", str(err), parent=self.root)
            return None
        except sqlite3.Error as err:
            if show_dialogs:
                messagebox.showerror(
                    "Database Error",
                    f"Could not save the expense:\n{err}",
                    parent=self.root,
                )
            return None

        self.clear_add_form()
        self.refresh_home_page()
        self.refresh_view_expenses_page()
        self.refresh_summary_page()

        if show_dialogs:
            messagebox.showinfo(
                "Expense Added",
                "Your expense has been saved successfully!",
                parent=self.root,
            )
        return expense_id

    # ------------------------------------------------------------------
    # 3. View Expenses Page
    # ------------------------------------------------------------------
    def _build_view_expenses_page(self, parent):
        """Create the View Expenses table and delete controls."""
        page = tk.Frame(parent, bg=COLORS["bg"])

        card = create_card(page, padx=24, pady=20)
        card.pack(fill="both", expand=True)

        top_bar = tk.Frame(card, bg=COLORS["surface"])
        top_bar.pack(fill="x", pady=(0, 12))

        title_area = tk.Frame(top_bar, bg=COLORS["surface"])
        title_area.pack(side="left")

        tk.Label(
            title_area,
            text="All Recorded Expenses",
            font=("Segoe UI", 15, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).pack(anchor="w")

        self.view_subtitle_label = tk.Label(
            title_area,
            text="Select a row and click Delete Expense to remove a record.",
            font=("Segoe UI", 9),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        )
        self.view_subtitle_label.pack(anchor="w")

        self.delete_button = self._make_danger_button(
            top_bar,
            text="Delete Selected Expense",
            command=self.handle_delete_expense,
        )
        self.delete_button.pack(side="right")

        # Table container with vertical scrollbar
        table_frame = tk.Frame(card, bg=COLORS["surface"])
        table_frame.pack(fill="both", expand=True)

        columns = ("name", "amount", "category", "date")
        self.expenses_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            style="Expense.Treeview",
            selectmode="browse",
        )
        self.expenses_tree.heading("name", text="Expense Name", anchor="w")
        self.expenses_tree.heading("amount", text="Amount", anchor="e")
        self.expenses_tree.heading("category", text="Category", anchor="center")
        self.expenses_tree.heading("date", text="Date", anchor="center")

        self.expenses_tree.column("name", width=300, anchor="w")
        self.expenses_tree.column("amount", width=120, anchor="e")
        self.expenses_tree.column("category", width=150, anchor="center")
        self.expenses_tree.column("date", width=130, anchor="center")

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.expenses_tree.yview,
        )
        self.expenses_tree.configure(yscrollcommand=scrollbar.set)

        self.expenses_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        return page

    def refresh_view_expenses_page(self):
        """Reload all expenses into the View Expenses table."""
        for item_id in self.expenses_tree.get_children():
            self.expenses_tree.delete(item_id)

        expenses = database.get_all_expenses(self.db_path)
        for item in expenses:
            # Store the database ID as the Treeview row ID (iid)
            self.expenses_tree.insert(
                "",
                "end",
                iid=str(item["id"]),
                values=(
                    item["name"],
                    format_currency(item["amount"]),
                    item["category"],
                    item["expense_date"],
                ),
            )

        count = len(expenses)
        label_word = "expense" if count == 1 else "expenses"
        self.view_subtitle_label.config(
            text=f"Showing {count} {label_word}. Select a row to delete it."
        )

    def handle_delete_expense(self, confirm=True, show_dialogs=True):
        """Delete the currently selected expense from the table and database."""
        selected_items = self.expenses_tree.selection()
        if not selected_items:
            if show_dialogs:
                messagebox.showwarning(
                    "No Expense Selected",
                    "Please select an expense in the table before clicking Delete.",
                    parent=self.root,
                )
            return False

        selected_iid = selected_items[0]
        row_values = self.expenses_tree.item(selected_iid, "values")
        expense_name = row_values[0] if row_values else "this expense"

        if confirm and show_dialogs:
            should_delete = messagebox.askyesno(
                "Confirm Delete",
                f"Are you sure you want to delete '{expense_name}'?",
                parent=self.root,
            )
            if not should_delete:
                return False

        try:
            deleted = database.delete_expense(int(selected_iid), db_path=self.db_path)
        except sqlite3.Error as err:
            if show_dialogs:
                messagebox.showerror(
                    "Database Error",
                    f"Could not delete the expense:\n{err}",
                    parent=self.root,
                )
            return False

        if deleted:
            self.refresh_view_expenses_page()
            self.refresh_home_page()
            self.refresh_summary_page()
        return deleted

    # ------------------------------------------------------------------
    # 4. Expense Summary Page
    # ------------------------------------------------------------------
    def _build_summary_page(self, parent):
        """Create the Expense Summary page with totals, categories, and months."""
        page = tk.Frame(parent, bg=COLORS["bg"])

        # Top overall total card
        total_card = create_card(page, padx=24, pady=18)
        total_card.pack(fill="x", pady=(0, 14))

        tk.Label(
            total_card,
            text="Total Expenses Summary",
            font=("Segoe UI", 12, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        ).pack(anchor="w")

        self.summary_total_label = tk.Label(
            total_card,
            text="$0.00 (0 expenses)",
            font=("Segoe UI", 22, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["primary"],
            pady=4,
        )
        self.summary_total_label.pack(anchor="w")

        # Two side-by-side breakdown cards
        tables_row = tk.Frame(page, bg=COLORS["bg"])
        tables_row.pack(fill="both", expand=True)
        tables_row.grid_columnconfigure(0, weight=1)
        tables_row.grid_columnconfigure(1, weight=1)
        tables_row.grid_rowconfigure(0, weight=1)

        # Category-wise breakdown card
        category_card = create_card(tables_row, padx=20, pady=18)
        category_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tk.Label(
            category_card,
            text="Category-Wise Expenses",
            font=("Segoe UI", 13, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).pack(anchor="w", pady=(0, 10))

        self.category_tree = ttk.Treeview(
            category_card,
            columns=("category", "count", "total"),
            show="headings",
            style="Expense.Treeview",
        )
        self.category_tree.heading("category", text="Category", anchor="w")
        self.category_tree.heading("count", text="Items", anchor="center")
        self.category_tree.heading("total", text="Total Spent", anchor="e")

        self.category_tree.column("category", width=140, anchor="w")
        self.category_tree.column("count", width=70, anchor="center")
        self.category_tree.column("total", width=120, anchor="e")
        self.category_tree.pack(fill="both", expand=True)

        # Monthly spending breakdown card
        monthly_card = create_card(tables_row, padx=20, pady=18)
        monthly_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        tk.Label(
            monthly_card,
            text="Monthly Spending",
            font=("Segoe UI", 13, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).pack(anchor="w", pady=(0, 10))

        monthly_table_frame = tk.Frame(monthly_card, bg=COLORS["surface"])
        monthly_table_frame.pack(fill="both", expand=True)

        self.monthly_tree = ttk.Treeview(
            monthly_table_frame,
            columns=("month", "count", "total"),
            show="headings",
            style="Expense.Treeview",
        )
        self.monthly_tree.heading("month", text="Month", anchor="w")
        self.monthly_tree.heading("count", text="Items", anchor="center")
        self.monthly_tree.heading("total", text="Total Spent", anchor="e")

        self.monthly_tree.column("month", width=160, anchor="w")
        self.monthly_tree.column("count", width=70, anchor="center")
        self.monthly_tree.column("total", width=120, anchor="e")

        monthly_scroll = ttk.Scrollbar(
            monthly_table_frame,
            orient="vertical",
            command=self.monthly_tree.yview,
        )
        self.monthly_tree.configure(yscrollcommand=monthly_scroll.set)

        self.monthly_tree.pack(side="left", fill="both", expand=True)
        monthly_scroll.pack(side="right", fill="y")

        return page

    def refresh_summary_page(self):
        """Reload overall, category-wise, and monthly summaries from SQLite."""
        totals = database.get_summary_totals(self.db_path)
        count = totals["total_count"]
        word = "expense" if count == 1 else "expenses"
        self.summary_total_label.config(
            text=f"{format_currency(totals['total_amount'])} ({count} {word})"
        )

        # Refresh category breakdown
        for item_id in self.category_tree.get_children():
            self.category_tree.delete(item_id)

        for row in database.get_category_summary(self.db_path):
            self.category_tree.insert(
                "",
                "end",
                values=(
                    row["category"],
                    row["count"],
                    format_currency(row["total_amount"]),
                ),
            )

        # Refresh monthly breakdown
        for item_id in self.monthly_tree.get_children():
            self.monthly_tree.delete(item_id)

        monthly_rows = database.get_monthly_summary(self.db_path)
        if not monthly_rows:
            self.monthly_tree.insert("", "end", values=("No records yet", "-", "$0.00"))
        else:
            for row in monthly_rows:
                self.monthly_tree.insert(
                    "",
                    "end",
                    values=(
                        format_month_label(row["month"]),
                        row["count"],
                        format_currency(row["total_amount"]),
                    ),
                )

    # ------------------------------------------------------------------
    # Reusable Styled Button Helpers
    # ------------------------------------------------------------------
    def _make_primary_button(self, parent, text, command):
        """Create a blue primary action button."""
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["primary"],
            fg=COLORS["surface"],
            activebackground=COLORS["primary_dark"],
            activeforeground=COLORS["surface"],
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=9,
            bd=0,
        )

    def _make_secondary_button(self, parent, text, command):
        """Create a soft-blue secondary button."""
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["primary_tint"],
            fg=COLORS["primary"],
            activebackground=COLORS["primary_soft"],
            activeforeground=COLORS["primary_dark"],
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=9,
            bd=0,
        )

    def _make_danger_button(self, parent, text, command):
        """Create a red delete action button."""
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["danger"],
            fg=COLORS["surface"],
            activebackground=COLORS["danger_dark"],
            activeforeground=COLORS["surface"],
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=8,
            bd=0,
        )


def main():
    """Launch the Student Expense Tracker desktop application."""
    root = tk.Tk()
    StudentExpenseTrackerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
