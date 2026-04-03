import type { Expense, ExpenseSummary } from "./types";
import { RateManager } from "./rateManager";

/**
 * Apply exchange rates to expenses, computing amountUsd.
 */
export function applyRates(
  expenses: Expense[],
  rateManager: RateManager
): void {
  for (const exp of expenses) {
    if (exp.currency === "USD") {
      exp.rate = 1.0;
      exp.amountUsd = Math.round(exp.amount * 100) / 100;
    } else {
      const rate = rateManager.getRate(exp.currency, exp.expenseDate);
      if (rate !== null) {
        exp.rate = rate;
        exp.amountUsd = Math.round(exp.amount * rate * 100) / 100;
      }
    }
  }
}

/**
 * Filter expenses by calendar year.
 */
export function filterByYear(expenses: Expense[], year: number): Expense[] {
  return expenses.filter((e) => e.expenseDate.getFullYear() === year);
}

/**
 * Compute aggregated summary.
 */
export function computeSummary(expenses: Expense[]): ExpenseSummary {
  const byCategory: Record<string, number> = {};
  const byCurrency: Record<string, number> = {};
  let totalUsd = 0;

  for (const exp of expenses) {
    totalUsd += exp.amountUsd;

    const cat = exp.category || "Other";
    byCategory[cat] = (byCategory[cat] ?? 0) + exp.amountUsd;

    byCurrency[exp.currency] = (byCurrency[exp.currency] ?? 0) + exp.amount;
  }

  return {
    totalUsd: Math.round(totalUsd * 100) / 100,
    count: expenses.length,
    byCategory,
    byCurrency,
  };
}

/**
 * Format a number as USD currency string.
 */
export function formatUsd(value: number): string {
  return value.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
  });
}

/**
 * Format a Date as YYYY-MM-DD.
 */
export function formatDate(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}
