"""Sophon Tool Registry.

Maps agent names to the tools they are allowed to use.
Each agent gets ONLY its registered tools via llm.bind_tools().

Usage:
    from sophon.tools import AGENT_TOOLS
    llm_with_tools = llm.bind_tools(AGENT_TOOLS["debt_structure"])
"""

from __future__ import annotations

# Note: debt_structure reads PDFs via Claude's native document API (no bind_tools).
# Tools listed here are available for agents that use explicit tool calling.
from sophon.tools.excel import format_btg_template, save_to_excel
from sophon.tools.pdf import load_pdf

AGENT_TOOLS: dict[str, list] = {
    "debt_structure": [load_pdf, format_btg_template, save_to_excel],
}
