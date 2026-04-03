import {
  RateManager,
  loadExpensesCsv,
  applyRates,
  filterByYear,
  computeSummary,
  formatUsd,
  formatDate,
} from "./core";
import type { Expense } from "./core";

// ─── State ──────────────────────────────────────────────────
const rateManager = new RateManager();
let allExpenses: Expense[] = [];

// ─── DOM refs ───────────────────────────────────────────────
const expenseFileInput = document.getElementById("expense-file") as HTMLInputElement;
const rateFileInput = document.getElementById("rate-file") as HTMLInputElement;
const yearSelect = document.getElementById("fiscal-year") as HTMLSelectElement;
const calculateBtn = document.getElementById("calculate-btn") as HTMLButtonElement;
const statusDiv = document.getElementById("status") as HTMLDivElement;
const resultSection = document.getElementById("result-section") as HTMLElement;
const summaryDiv = document.getElementById("summary") as HTMLDivElement;
const tableBody = document.querySelector("#expense-table tbody") as HTMLTableSectionElement;

// ─── Init ───────────────────────────────────────────────────
expenseFileInput.addEventListener("change", handleExpenseFile);
rateFileInput.addEventListener("change", handleRateFile);
calculateBtn.addEventListener("click", calculate);

// ─── File handlers ──────────────────────────────────────────
async function handleExpenseFile(): Promise<void> {
  const file = expenseFileInput.files?.[0];
  if (!file) return;

  try {
    allExpenses = await loadExpensesCsv(file);
    showStatus(`Expenses loaded: ${allExpenses.length} entries`, "success");
    populateYears();
    updateCalculateButton();
  } catch (e) {
    showStatus(
      `Load error: ${e instanceof Error ? e.message : String(e)}`,
      "error"
    );
  }
}

async function handleRateFile(): Promise<void> {
  const file = rateFileInput.files?.[0];
  if (!file) return;

  try {
    await rateManager.loadFromFile(file);
    showStatus(
      `Rates loaded: ${rateManager.count} records, currencies: ${rateManager.currencies.join(", ")}`,
      "success"
    );
    updateCalculateButton();
  } catch (e) {
    showStatus(
      `Rate load error: ${e instanceof Error ? e.message : String(e)}`,
      "error"
    );
  }
}

// ─── Year select ────────────────────────────────────────────
function populateYears(): void {
  yearSelect.innerHTML = "";
  const years = new Set(allExpenses.map((e) => e.expenseDate.getFullYear()));
  const sorted = [...years].sort((a, b) => b - a);
  for (const y of sorted) {
    const opt = document.createElement("option");
    opt.value = String(y);
    opt.textContent = String(y);
    yearSelect.appendChild(opt);
  }
}

function updateCalculateButton(): void {
  calculateBtn.disabled = !(allExpenses.length > 0 && rateManager.loaded);
}

// ─── Calculate ──────────────────────────────────────────────
function calculate(): void {
  const year = parseInt(yearSelect.value);
  if (isNaN(year)) return;

  const filtered = filterByYear(allExpenses, year);
  applyRates(filtered, rateManager);
  const summary = computeSummary(filtered);

  // Summary cards
  summaryDiv.innerHTML = `
    <div class="card highlight">
      <div class="card-label">Total (USD)</div>
      <div class="card-value">${formatUsd(summary.totalUsd)}</div>
    </div>
    <div class="card">
      <div class="card-label">Entries</div>
      <div class="card-value">${summary.count}</div>
    </div>
    <div class="card">
      <div class="card-label">Categories</div>
      <div class="card-value">${Object.keys(summary.byCategory).length}</div>
    </div>
    <div class="card">
      <div class="card-label">Currencies</div>
      <div class="card-value">${Object.keys(summary.byCurrency).length}</div>
    </div>
  `;

  // Table
  tableBody.innerHTML = "";
  for (const exp of filtered) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${formatDate(exp.expenseDate)}</td>
      <td>${exp.category}</td>
      <td>${exp.description}</td>
      <td class="num">${exp.amount.toLocaleString("en-US", { minimumFractionDigits: 2 })}</td>
      <td>${exp.currency}</td>
      <td class="num">${exp.rate > 0 ? exp.rate.toFixed(4) : "N/A"}</td>
      <td class="num">${exp.rate > 0 ? formatUsd(exp.amountUsd) : "N/A"}</td>
    `;
    tableBody.appendChild(tr);
  }

  resultSection.hidden = false;
  showStatus(`Calculated ${summary.count} expenses for ${year}: ${formatUsd(summary.totalUsd)}`, "success");
}

// ─── Status ─────────────────────────────────────────────────
function showStatus(
  msg: string,
  type: "success" | "error" | "warn" = "success"
): void {
  statusDiv.textContent = msg;
  statusDiv.className = `status-area status-${type}`;
}
