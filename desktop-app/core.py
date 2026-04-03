"""Business logic for Expense Report Currency Converter.

This module is UI-independent: no PySide6 imports.
Demonstrates the same architecture as a production desktop app:
  - Data model with dataclasses
  - CSV-based data loading
  - Exchange rate lookup with fallback logic
  - Summary computation
"""
from datetime import date, datetime
from dataclasses import dataclass, field
from typing import Optional, List
import csv
import os


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Expense:
    """A single expense entry."""
    expense_date: date
    category: str
    description: str
    amount: float
    currency: str  # e.g. "EUR", "GBP", "JPY"
    rate: float = 0.0  # exchange rate to USD
    amount_usd: float = 0.0  # converted amount

    @property
    def converted(self) -> bool:
        return self.rate > 0


@dataclass
class ExpenseSummary:
    """Aggregated totals for a set of expenses."""
    total_usd: float = 0.0
    count: int = 0
    by_category: dict = field(default_factory=dict)
    by_currency: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Exchange rate manager
# ---------------------------------------------------------------------------

class RateManager:
    """Manages exchange rates from a CSV file.

    CSV format:
        date,USD,EUR,GBP,JPY
        2025/01/06,1.0000,1.0350,1.2520,0.006494
        ...

    Rates are expressed as: 1 unit of currency = X USD.
    If a rate is not available for the exact date, the most recent
    prior date's rate is used (same fallback logic as production app).
    """

    def __init__(self):
        self._rates: list[dict] = []
        self.loaded = False
        self.currencies: list[str] = []

    def load(self, filepath: str) -> str:
        """Load exchange rates from CSV. Returns status message."""
        try:
            rates = []
            with open(filepath, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None:
                    return "Error: empty CSV file"
                self.currencies = [
                    c for c in reader.fieldnames if c != "date"
                ]
                for row in reader:
                    try:
                        d = datetime.strptime(row["date"], "%Y/%m/%d").date()
                    except (ValueError, KeyError):
                        continue
                    entry = {"date": d}
                    for cur in self.currencies:
                        try:
                            entry[cur] = float(row[cur])
                        except (ValueError, KeyError):
                            entry[cur] = None
                    rates.append(entry)

            rates.sort(key=lambda r: r["date"])
            self._rates = rates
            self.loaded = True
            start = rates[0]["date"].strftime("%Y/%m/%d")
            end = rates[-1]["date"].strftime("%Y/%m/%d")
            return (
                f"Rates loaded: {len(rates)} records "
                f"({start} to {end}), "
                f"currencies: {', '.join(self.currencies)}"
            )
        except Exception as exc:
            self.loaded = False
            return f"Rate loading error: {exc}"

    def get_rate(self, currency: str, target: date) -> Optional[float]:
        """Return the exchange rate for a currency on or before target date.

        Uses fallback: if no rate exists for the exact date,
        the most recent prior date's rate is used.
        """
        if not self._rates or currency not in self.currencies:
            return None
        candidates = [r for r in self._rates if r["date"] <= target]
        if not candidates:
            return None
        entry = candidates[-1]
        return entry.get(currency)


# ---------------------------------------------------------------------------
# CSV loader
# ---------------------------------------------------------------------------

def load_expenses(filepath: str) -> tuple[List[Expense], str]:
    """Load expenses from a CSV file.

    CSV format:
        date,category,description,amount,currency
        2025/03/15,Travel,Flight to NYC,450.00,EUR
        ...

    Returns (expenses, status_message).
    """
    expenses: List[Expense] = []
    try:
        with open(filepath, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            required = {"date", "category", "description", "amount", "currency"}
            if reader.fieldnames is None:
                return [], "Error: empty CSV file"
            missing = required - set(reader.fieldnames)
            if missing:
                return [], f"Missing columns: {', '.join(missing)}"

            for row in reader:
                try:
                    d = datetime.strptime(row["date"], "%Y/%m/%d").date()
                    amt = float(row["amount"])
                except (ValueError, KeyError):
                    continue
                expenses.append(Expense(
                    expense_date=d,
                    category=row.get("category", ""),
                    description=row.get("description", ""),
                    amount=amt,
                    currency=row.get("currency", "USD").upper(),
                ))

        expenses.sort(key=lambda e: e.expense_date)
        return expenses, f"Expenses loaded: {len(expenses)} entries"
    except Exception as exc:
        return [], f"Expense loading error: {exc}"


# ---------------------------------------------------------------------------
# Calculation
# ---------------------------------------------------------------------------

def apply_rates(expenses: List[Expense], rate_mgr: RateManager) -> None:
    """Apply exchange rates to expenses, computing amount_usd."""
    for exp in expenses:
        if exp.currency == "USD":
            exp.rate = 1.0
            exp.amount_usd = round(exp.amount, 2)
        else:
            rate = rate_mgr.get_rate(exp.currency, exp.expense_date)
            if rate is not None:
                exp.rate = rate
                exp.amount_usd = round(exp.amount * rate, 2)


def filter_by_year(expenses: List[Expense], year: int) -> List[Expense]:
    """Filter expenses to a specific calendar year."""
    return [e for e in expenses if e.expense_date.year == year]


def compute_summary(expenses: List[Expense]) -> ExpenseSummary:
    """Compute aggregated summary of expenses."""
    summary = ExpenseSummary()
    summary.count = len(expenses)
    for exp in expenses:
        summary.total_usd += exp.amount_usd
        # By category
        cat = exp.category or "Other"
        summary.by_category[cat] = summary.by_category.get(cat, 0.0) + exp.amount_usd
        # By currency
        summary.by_currency[exp.currency] = (
            summary.by_currency.get(exp.currency, 0.0) + exp.amount
        )
    summary.total_usd = round(summary.total_usd, 2)
    return summary
