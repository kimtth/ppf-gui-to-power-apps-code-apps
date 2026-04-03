/**
 * Data types for Expense Report Currency Converter.
 */

export interface Expense {
  expenseDate: Date;
  category: string;
  description: string;
  amount: number;
  currency: string;
  rate: number;
  amountUsd: number;
}

export interface RateRecord {
  date: Date;
  rates: Record<string, number>;
}

export interface ExpenseSummary {
  totalUsd: number;
  count: number;
  byCategory: Record<string, number>;
  byCurrency: Record<string, number>;
}
