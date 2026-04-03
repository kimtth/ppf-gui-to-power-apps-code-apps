import type { Expense } from "./types";

/**
 * Parse expense entries from a CSV file.
 *
 * CSV format:
 *   date,category,description,amount,currency
 *   2025/03/15,Travel,Flight to NYC,450.00,EUR
 */
export async function loadExpensesCsv(file: File): Promise<Expense[]> {
  const text = await file.text();
  const lines = text.trim().split(/\r?\n/);
  if (lines.length < 2) return [];

  const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());
  const dateIdx = headers.indexOf("date");
  const catIdx = headers.indexOf("category");
  const descIdx = headers.indexOf("description");
  const amtIdx = headers.indexOf("amount");
  const curIdx = headers.indexOf("currency");

  if (dateIdx < 0 || amtIdx < 0 || curIdx < 0) {
    throw new Error("Missing required columns: date, amount, currency");
  }

  const expenses: Expense[] = [];

  for (let i = 1; i < lines.length; i++) {
    const cols = lines[i].split(",").map((c) => c.trim());
    const match = cols[dateIdx]?.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);
    if (!match) continue;

    const d = new Date(
      parseInt(match[1]),
      parseInt(match[2]) - 1,
      parseInt(match[3])
    );
    const amount = parseFloat(cols[amtIdx]);
    if (isNaN(amount)) continue;

    expenses.push({
      expenseDate: d,
      category: cols[catIdx] ?? "",
      description: cols[descIdx] ?? "",
      amount,
      currency: (cols[curIdx] ?? "USD").toUpperCase(),
      rate: 0,
      amountUsd: 0,
    });
  }

  expenses.sort((a, b) => a.expenseDate.getTime() - b.expenseDate.getTime());
  return expenses;
}
