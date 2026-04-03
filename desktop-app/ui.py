"""GUI for Expense Report Currency Converter.

Demonstrates a PySide6 desktop application with:
  - File selection for CSV inputs
  - Year filter
  - Summary cards
  - Data table with computed columns
  - Same architecture as the production app being migrated
"""
import sys
from pathlib import Path
from typing import Optional, List

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QComboBox,
    QFileDialog, QGroupBox, QHeaderView, QFrame,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from core import (
    Expense, RateManager, load_expenses, apply_rates,
    filter_by_year, compute_summary,
)


# ---------------------------------------------------------------------------
# Summary card widget
# ---------------------------------------------------------------------------

class SummaryCard(QFrame):
    """Displays a single metric value with a label."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(4)

        lbl_title = QLabel(title)
        lbl_title.setAlignment(Qt.AlignCenter)

        self.lbl_value = QLabel("---")
        self.lbl_value.setAlignment(Qt.AlignCenter)
        f = QFont()
        f.setPointSize(14)
        f.setBold(True)
        self.lbl_value.setFont(f)

        layout.addWidget(lbl_title)
        layout.addWidget(self.lbl_value)

    def set_value(self, text: str):
        self.lbl_value.setText(text)


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.rate_mgr = RateManager()
        self.all_expenses: List[Expense] = []
        self.year_expenses: List[Expense] = []

        script_dir = Path(__file__).parent
        data_dir = script_dir / "data"
        self._default_expenses = str(data_dir / "expenses.csv")
        self._default_rates = str(data_dir / "rates.csv")

        self.setWindowTitle("Expense Report - Currency Converter")
        self.setMinimumSize(900, 600)

        self._build_ui()
        self._auto_load()

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setSpacing(8)
        layout.setContentsMargins(10, 10, 10, 10)

        # ── File settings ──
        file_grp = QGroupBox("File Settings")
        fl = QVBoxLayout(file_grp)

        # Expense file
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Expenses CSV:"))
        self.lbl_expense_file = QLabel("(none)")
        row1.addWidget(self.lbl_expense_file, 1)
        btn_expense = QPushButton("Browse...")
        btn_expense.clicked.connect(self._browse_expenses)
        row1.addWidget(btn_expense)
        fl.addLayout(row1)

        # Rate file
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Rates CSV:"))
        self.lbl_rate_file = QLabel("(none)")
        row2.addWidget(self.lbl_rate_file, 1)
        btn_rate = QPushButton("Browse...")
        btn_rate.clicked.connect(self._browse_rates)
        row2.addWidget(btn_rate)
        fl.addLayout(row2)

        # Year selector + Calculate
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Year:"))
        self.cmb_year = QComboBox()
        self.cmb_year.setMinimumWidth(100)
        row3.addWidget(self.cmb_year)
        row3.addStretch()
        self.btn_calc = QPushButton("Calculate")
        self.btn_calc.setEnabled(False)
        self.btn_calc.clicked.connect(self._calculate)
        row3.addWidget(self.btn_calc)
        fl.addLayout(row3)

        layout.addWidget(file_grp)

        # ── Status ──
        self.lbl_status = QLabel("")
        layout.addWidget(self.lbl_status)

        # ── Summary cards ──
        cards_layout = QHBoxLayout()
        self.card_count = SummaryCard("Entries")
        self.card_total = SummaryCard("Total (USD)")
        self.card_categories = SummaryCard("Categories")
        cards_layout.addWidget(self.card_count)
        cards_layout.addWidget(self.card_total)
        cards_layout.addWidget(self.card_categories)
        layout.addLayout(cards_layout)

        # ── Table ──
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Date", "Category", "Description",
            "Amount", "Currency", "Rate", "USD Amount",
        ])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

    def _auto_load(self):
        """Auto-load default files if they exist."""
        if Path(self._default_rates).exists():
            msg = self.rate_mgr.load(self._default_rates)
            self.lbl_rate_file.setText(Path(self._default_rates).name)
            self._set_status(msg)

        if Path(self._default_expenses).exists():
            self.all_expenses, msg = load_expenses(self._default_expenses)
            self.lbl_expense_file.setText(
                Path(self._default_expenses).name
            )
            self._set_status(msg)
            self._populate_years()

        self._update_calc_button()

    def _browse_expenses(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Expenses CSV", "", "CSV Files (*.csv)"
        )
        if not path:
            return
        self.all_expenses, msg = load_expenses(path)
        self.lbl_expense_file.setText(Path(path).name)
        self._set_status(msg)
        self._populate_years()
        self._update_calc_button()

    def _browse_rates(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Exchange Rates CSV", "", "CSV Files (*.csv)"
        )
        if not path:
            return
        msg = self.rate_mgr.load(path)
        self.lbl_rate_file.setText(Path(path).name)
        self._set_status(msg)
        self._update_calc_button()

    def _populate_years(self):
        self.cmb_year.clear()
        years = sorted(
            {e.expense_date.year for e in self.all_expenses}, reverse=True
        )
        for y in years:
            self.cmb_year.addItem(str(y), y)

    def _update_calc_button(self):
        self.btn_calc.setEnabled(
            bool(self.all_expenses) and self.rate_mgr.loaded
        )

    def _calculate(self):
        year = self.cmb_year.currentData()
        if year is None:
            return

        self.year_expenses = filter_by_year(self.all_expenses, year)
        apply_rates(self.year_expenses, self.rate_mgr)
        summary = compute_summary(self.year_expenses)

        # Update cards
        self.card_count.set_value(str(summary.count))
        self.card_total.set_value(f"${summary.total_usd:,.2f}")
        self.card_categories.set_value(str(len(summary.by_category)))

        # Update table
        self.table.setRowCount(len(self.year_expenses))
        for i, exp in enumerate(self.year_expenses):
            self.table.setItem(i, 0, QTableWidgetItem(
                exp.expense_date.strftime("%Y-%m-%d")
            ))
            self.table.setItem(i, 1, QTableWidgetItem(exp.category))
            self.table.setItem(i, 2, QTableWidgetItem(exp.description))
            self.table.setItem(i, 3, QTableWidgetItem(f"{exp.amount:,.2f}"))
            self.table.setItem(i, 4, QTableWidgetItem(exp.currency))
            self.table.setItem(i, 5, QTableWidgetItem(
                f"{exp.rate:.4f}" if exp.rate else "N/A"
            ))
            self.table.setItem(i, 6, QTableWidgetItem(
                f"${exp.amount_usd:,.2f}" if exp.converted else "N/A"
            ))

        self._set_status(
            f"Calculated {summary.count} expenses for {year}: "
            f"Total ${summary.total_usd:,.2f} USD"
        )

    def _set_status(self, msg: str):
        self.lbl_status.setText(msg)
