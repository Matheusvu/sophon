"""LLM client factory for Sophon.

Provides a real Anthropic client or a mock client for testing/development.
Agents never import `anthropic` directly — they always go through get_llm_client().

Usage:
    # In agents (respects SOPHON_MOCK env var):
    client = get_llm_client()

    # In tests (always mock, no API key needed):
    client = MockLLMClient(fixture_path="eval/fixtures/debt_structure_response.json")

    # Explicit real client:
    client = get_llm_client(mock=False)

Switching from mock to real: set SOPHON_MOCK=false (or remove it) and provide
ANTHROPIC_API_KEY. The agent code does not change.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Mock client — mirrors the Anthropic messages.create() interface exactly
# ---------------------------------------------------------------------------


class _MockContent:
    """Mimics anthropic.types.ContentBlock."""

    def __init__(self, text: str) -> None:
        self.text = text


class _MockMessage:
    """Mimics anthropic.types.Message."""

    def __init__(self, text: str) -> None:
        self.content = [_MockContent(text)]
        self.stop_reason = "end_turn"
        self.model = "mock"


class _MockMessages:
    """Mimics the client.messages namespace."""

    def __init__(self, fixture_path: str) -> None:
        self._fixture_path = fixture_path

    def create(self, **kwargs: Any) -> _MockMessage:
        """Return fixture JSON instead of calling the Anthropic API."""
        path = Path(self._fixture_path)
        if not path.exists():
            raise FileNotFoundError(
                f"Mock fixture not found: {self._fixture_path}\n"
                "Create it or point MockLLMClient to an existing fixture."
            )
        text = path.read_text(encoding="utf-8")
        # Validate it's real JSON so tests fail fast on bad fixtures
        json.loads(text)
        return _MockMessage(text)


class MockLLMClient:
    """Drop-in replacement for the Anthropic client that returns fixture data.

    Mirrors the interface: client.messages.create(**kwargs) -> Message
    No network calls. No API key required.

    Args:
        fixture_path: Path to a JSON file containing the mock LLM response text.
    """

    def __init__(self, fixture_path: str) -> None:
        self.messages = _MockMessages(fixture_path)


# ---------------------------------------------------------------------------
# Real client wrapper (thin pass-through)
# ---------------------------------------------------------------------------


class _RealLLMClient:
    """Thin wrapper around anthropic.Anthropic so agents always get the same interface."""

    def __init__(self) -> None:
        try:
            import anthropic  # noqa: PLC0415
        except ImportError as e:
            raise ImportError(
                "anthropic package not installed. Run: pip install anthropic"
            ) from e
        self._client = anthropic.Anthropic()
        self.messages = self._client.messages


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

_DEFAULT_FIXTURE = "eval/fixtures/debt_structure_response.json"


def get_llm_client(
    mock: bool | None = None,
    fixture_path: str = _DEFAULT_FIXTURE,
) -> MockLLMClient | _RealLLMClient:
    """Return an LLM client — real or mock.

    Args:
        mock: If True, return MockLLMClient. If None, check SOPHON_MOCK env var.
              Defaults to mock=True when SOPHON_MOCK=true, else real.
        fixture_path: Path to fixture JSON, only used when mock=True.

    Returns:
        MockLLMClient if mock mode, else a real Anthropic client wrapper.
    """
    if mock is None:
        mock = os.getenv("SOPHON_MOCK", "false").lower() == "true"

    if mock:
        return MockLLMClient(fixture_path=fixture_path)

    return _RealLLMClient()
