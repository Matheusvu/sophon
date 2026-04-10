"""Evaluators for Sophon agent outputs.

Two types:
1. LLM-as-judge (critic): Separate LLM evaluates output objectively.
   The critic sees ONLY the output, not the agent's reasoning.
2. Heuristic (completeness): Checks if expected fields are present.
"""

from __future__ import annotations

import json
from pathlib import Path


def run_critic_eval(agent_output: dict, agent_name: str) -> dict:
    """LLM-as-judge evaluation.

    A separate LLM call with the critic prompt evaluates the agent's output.
    The critic has no access to the agent's context — only the raw output.

    Returns:
        {"verdict": "APPROVED" | "NEEDS_REVISION" | "ERROR", "feedback": str | None}
    """
    from langchain_anthropic import ChatAnthropic

    critic_prompt_path = Path("sophon/prompts/critic.txt")
    if not critic_prompt_path.exists():
        return {"verdict": "ERROR", "feedback": "Critic prompt file not found"}

    critic_prompt = critic_prompt_path.read_text()

    # Format the output for the critic
    output_str = json.dumps(agent_output, default=str, ensure_ascii=False, indent=2)
    # Truncate if too long (critic doesn't need the full output for very large extractions)
    if len(output_str) > 10_000:
        output_str = output_str[:10_000] + "\n... [truncated]"

    try:
        llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=1000)
        result = llm.invoke([
            {"role": "system", "content": critic_prompt},
            {"role": "user", "content": f"Agent: {agent_name}\n\nOutput:\n{output_str}"},
        ])

        text = result.content.strip()
        if text.startswith("APPROVED"):
            return {"verdict": "APPROVED", "feedback": None}
        return {"verdict": "NEEDS_REVISION", "feedback": text}

    except Exception as e:
        return {"verdict": "ERROR", "feedback": f"Critic failed: {e}"}


def run_completeness_check(agent_output: dict, agent_name: str) -> float:
    """Heuristic check: are expected output fields present?

    Returns a score between 0.0 (nothing found) and 1.0 (all fields present).
    This is a fast, cheap check that doesn't require an LLM call.
    """
    expected = EXPECTED_FIELDS.get(agent_name, [])
    if not expected:
        return 1.0

    output_str = json.dumps(agent_output, default=str).lower()
    present = sum(1 for field in expected if field.lower() in output_str)
    return round(present / len(expected), 2)


# Expected output fields per agent.
# Used by the completeness heuristic. NOT exhaustive — just the critical fields.
EXPECTED_FIELDS: dict[str, list[str]] = {
    "debt_structure": [
        "bank",
        "outstanding_amount",
        "interest_rate",
        "maturity_date",
        "product_type",
    ],
    "cap_table": [
        "entity_name",
        "ownership_pct",
        "relationship",
    ],
    "financial_highlights": [
        "revenue",
        "ebitda",
        "net_income",
        "net_debt",
        "leverage",
        "margin",
    ],
    "company_overview": [
        "description",
        "market",
        "products",
    ],
    "covenant_review": [
        "covenant_type",
        "threshold",
        "frequency",
    ],
}
