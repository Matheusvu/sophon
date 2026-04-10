"""Debt Structure extraction agent.

Sends a PDF to Claude's native document API and extracts the company's
debt schedule (endividamento bancário) into BTG standard format.

Contract:
    Input:  state["metadata"]["input_file"] — path to a PDF
    Output: {"agent_results": {"debt_structure": {...}}}

To run in isolation:
    python -m eval.runner --agent debt_structure --file path/to/file.pdf

To run with mock (no API key):
    SOPHON_MOCK=true python -m eval.runner --agent debt_structure --file path/to/file.pdf
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sophon.llm import MockLLMClient, get_llm_client
from sophon.state import SophonState
from sophon.tools.excel import format_btg_template
from sophon.tools.pdf import load_pdf

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "agents" / "debt_structure.txt"


def _load_prompt() -> str:
    return _PROMPT_PATH.read_text(encoding="utf-8")


def debt_structure_agent(
    state: SophonState,
    client: Any = None,
) -> dict:
    """Extract debt structure from a PDF using Claude's native document reading.

    Claude receives the raw PDF bytes and applies its vision capabilities to
    extract the debt schedule — no Python-side PDF parsing.

    Args:
        state: Current SophonState. Reads metadata["input_file"].
        client: LLM client (real Anthropic or MockLLMClient). If None,
                get_llm_client() is called, which respects the SOPHON_MOCK env var.

    Returns:
        Partial state update dict with keys:
          - agent_results.debt_structure: {raw, formatted, flags, total_outstanding}
          - errors: list of error strings (only present on parse failure)
    """
    if client is None:
        client = get_llm_client()

    input_file: str = state["metadata"]["input_file"]
    prompt = _load_prompt()

    # Load PDF as base64 — Claude reads it natively via the document API
    pdf_b64 = load_pdf(input_file)

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": pdf_b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": prompt + "\n\nRespond with JSON only. No explanation, no markdown.",
                    },
                ],
            }
        ],
    )

    raw_text: str = response.content[0].text

    try:
        parsed: dict = json.loads(raw_text)
    except json.JSONDecodeError as e:
        return {
            "agent_results": {"debt_structure": raw_text},
            "errors": [f"debt_structure: LLM returned non-JSON ({e})"],
        }

    # Support both {"debt_schedule": [...]} and a bare list
    debt_schedule: list[dict] = (
        parsed.get("debt_schedule", parsed)
        if isinstance(parsed, dict)
        else parsed
    )

    return {
        "agent_results": {
            "debt_structure": {
                "raw": debt_schedule,
                "formatted": format_btg_template(debt_schedule),
                "flags": parsed.get("flags", []) if isinstance(parsed, dict) else [],
                "total_outstanding": parsed.get("total_outstanding") if isinstance(parsed, dict) else None,
            }
        }
    }
