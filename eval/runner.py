"""Run a single agent in isolation on a single input.

This is the foundational eval primitive. It constructs a minimal fake state,
runs one agent function, and returns the raw output. No graph, no orchestrator,
no critic loop. Just: input → agent → output.

Usage:
    python -m eval.runner --agent debt_structure --file eval/datasets/debt_structure/company_a.pdf
"""

from __future__ import annotations

import argparse
import json
import sys
import time

from sophon.state import SophonState


def run_agent_isolated(
    agent_name: str,
    input_file: str,
    task_description: str | None = None,
) -> dict:
    """Run an agent standalone, completely outside the graph.

    Args:
        agent_name: Name matching a key in AGENT_REGISTRY.
        input_file: Path to the input file.
        task_description: Optional override for the task prompt.

    Returns:
        The agent's partial state update dict.
    """
    # Import here to avoid circular deps during early development
    from sophon.agents import AGENT_REGISTRY

    if agent_name not in AGENT_REGISTRY:
        available = ", ".join(AGENT_REGISTRY.keys())
        raise ValueError(f"Unknown agent '{agent_name}'. Available: {available}")

    # Build minimal state — just enough for the agent contract
    state: SophonState = {
        "user_request": task_description or f"Process {input_file}",
        "plan": [
            {
                "agent": agent_name,
                "description": task_description
                or f"Extract and format data from {input_file}",
                "inputs": [input_file],
                "order": 0,
                "status": "pending",
            }
        ],
        "plan_approved": True,
        "current_step": 0,
        "agent_results": {},
        "critic_feedback": "",
        "critic_iteration": 0,
        "final_output": {},
        "errors": [],
        "metadata": {"deal_id": "eval", "input_file": input_file},
    }

    agent_fn = AGENT_REGISTRY[agent_name]
    return agent_fn(state)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a Sophon agent on a single file.")
    parser.add_argument("--agent", required=True, help="Agent name (e.g., debt_structure)")
    parser.add_argument("--file", required=True, help="Path to input file")
    parser.add_argument("--task", default=None, help="Custom task description")
    args = parser.parse_args()

    print(f"Running {args.agent} on {args.file}...")
    start = time.time()

    try:
        result = run_agent_isolated(args.agent, args.file, args.task)
        elapsed = time.time() - start
        print(f"\n✓ Completed in {elapsed:.1f}s")
        print(json.dumps(result, indent=2, default=str, ensure_ascii=False))
    except Exception as e:
        elapsed = time.time() - start
        print(f"\n✗ Failed after {elapsed:.1f}s: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
