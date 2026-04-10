# Debt Structure Test Dataset

Real debt schedule documents from past CNS deals (anonymized).

## Target: 10+ files

Add real PDFs and Excel files containing company debt schedules (endividamento bancário).
Anonymize client names before committing.

## Expected Output Format

Each file should produce a list of dicts with keys:
- `bank` (string): Creditor institution name
- `outstanding_amount` (float): In BRL thousands
- `interest_rate` (string): e.g., "CDI + 2.5%"
- `maturity_date` (string): Format MM/YYYY
- `product_type` (string): e.g., CCB, Debenture, FIDC

## Edge Cases to Include

- [ ] Standard PDF table (baseline)
- [ ] Excel file with debt schedule
- [ ] Scanned/image PDF (OCR required)
- [ ] Multiple tables across pages
- [ ] Amounts in R$ millions (not thousands)
- [ ] Fixed rates (not CDI-linked)
- [ ] Missing fields (no collateral column, no amortization)
- [ ] Very large debt schedule (20+ instruments)
- [ ] Poor quality scan / low resolution
- [ ] Mixed Portuguese/English headers
