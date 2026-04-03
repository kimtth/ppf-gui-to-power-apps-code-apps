import type { RateRecord } from "./types";

/**
 * Manages exchange rates loaded from a CSV file.
 *
 * CSV format:
 *   date,USD,EUR,GBP,JPY
 *   2025/01/06,1.0000,1.0350,1.2520,0.006494
 *
 * Rates are: 1 unit of currency = X USD.
 * Fallback: if no rate on the exact date, uses the most recent prior date.
 */
export class RateManager {
  private records: RateRecord[] = [];

  get loaded(): boolean {
    return this.records.length > 0;
  }

  get count(): number {
    return this.records.length;
  }

  get currencies(): string[] {
    if (this.records.length === 0) return [];
    return Object.keys(this.records[0].rates);
  }

  /**
   * Load rates from a CSV File object.
   */
  async loadFromFile(file: File): Promise<void> {
    const text = await file.text();
    this.parseCSV(text);
  }

  /**
   * Load rates from raw CSV text.
   */
  loadFromText(text: string): void {
    this.parseCSV(text);
  }

  /**
   * Get the exchange rate for a currency on or before a target date.
   */
  getRate(currency: string, target: Date): number | null {
    if (this.records.length === 0) return null;

    const targetTime = target.getTime();
    let best: RateRecord | null = null;

    for (const rec of this.records) {
      if (rec.date.getTime() <= targetTime) {
        best = rec;
      } else {
        break;
      }
    }

    if (!best) return null;
    return best.rates[currency] ?? null;
  }

  private parseCSV(text: string): void {
    const lines = text.trim().split(/\r?\n/);
    if (lines.length < 2) return;

    const headers = lines[0].split(",").map((h) => h.trim());

    const records: RateRecord[] = [];

    for (let i = 1; i < lines.length; i++) {
      const cols = lines[i].split(",").map((c) => c.trim());
      const dateStr = cols[0];
      const match = dateStr.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);
      if (!match) continue;

      const d = new Date(
        parseInt(match[1]),
        parseInt(match[2]) - 1,
        parseInt(match[3])
      );

      const rates: Record<string, number> = {};
      for (let j = 1; j < headers.length; j++) {
        const val = parseFloat(cols[j]);
        if (!isNaN(val)) {
          rates[headers[j]] = val;
        }
      }

      records.push({ date: d, rates });
    }

    records.sort((a, b) => a.date.getTime() - b.date.getTime());
    this.records = records;
  }
}
