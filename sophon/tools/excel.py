"""Excel tools for Sophon.

Handles writing structured agent output to BTG-formatted Excel files.
All column naming and template structure is defined here — not in the agent.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

# ---------------------------------------------------------------------------
# BTG standard schema for the debt structure table
# ---------------------------------------------------------------------------

# Ordered list of column keys (determines column order in Excel)
BTG_DEBT_COLUMNS: list[str] = [
    "bank",
    "outstanding_amount",
    "interest_rate",
    "maturity_date",
    "product_type",
    "collateral",
    "amortization",
]

# Human-readable Portuguese labels for each column header
BTG_COLUMN_LABELS: dict[str, str] = {
    "bank": "Banco / Credor",
    "outstanding_amount": "Saldo Devedor (R$ mil)",
    "interest_rate": "Taxa de Juros",
    "maturity_date": "Vencimento",
    "product_type": "Produto",
    "collateral": "Garantia",
    "amortization": "Amortização",
}

# BTG brand colors
_HEADER_BG = "1F3864"   # dark navy
_HEADER_FG = "FFFFFF"   # white text


def format_btg_template(raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Map raw LLM output to the BTG standard debt column structure.

    Keeps only the expected BTG columns. Missing fields are set to None.
    Extra fields returned by the LLM are silently dropped.

    Args:
        raw_data: List of debt instrument dicts, as returned by the agent.

    Returns:
        List of dicts with exactly the keys defined in BTG_DEBT_COLUMNS.
    """
    formatted: list[dict[str, Any]] = []
    for row in raw_data:
        formatted.append({col: row.get(col) for col in BTG_DEBT_COLUMNS})
    return formatted


def save_to_excel(
    data: list[dict[str, Any]],
    output_path: str,
    sheet_name: str = "Debt Structure",
) -> str:
    """Write formatted debt data to an Excel file in BTG template style.

    Creates parent directories if they don't exist. Overwrites the file
    if it already exists.

    Args:
        data: List of dicts with BTG column keys (output of format_btg_template).
        output_path: Where to write the .xlsx file.
        sheet_name: Name of the worksheet tab.

    Returns:
        output_path (for easy chaining into state updates).
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_name

    header_fill = PatternFill("solid", fgColor=_HEADER_BG)
    header_font = Font(color=_HEADER_FG, bold=True)

    # Header row
    for col_idx, col_key in enumerate(BTG_DEBT_COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=BTG_COLUMN_LABELS[col_key])
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Data rows
    for row_idx, row in enumerate(data, start=2):
        for col_idx, col_key in enumerate(BTG_DEBT_COLUMNS, start=1):
            ws.cell(row=row_idx, column=col_idx, value=row.get(col_key))

    # Auto-fit column widths (cap at 40 chars)
    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
