"""Sophon Agent Registry.

Maps agent names to their functions. Populated as agents are built.
The eval harness and graph dispatcher both use this registry.

Usage:
    from sophon.agents import AGENT_REGISTRY
    agent_fn = AGENT_REGISTRY["debt_structure"]
    result = agent_fn(state)
"""

from __future__ import annotations

from typing import Callable

from sophon.agents.debt_structure import debt_structure_agent

AGENT_REGISTRY: dict[str, Callable] = {
    "debt_structure": debt_structure_agent,
}
