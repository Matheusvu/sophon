"""PDF tools for Sophon.

Provides file loading utilities for passing PDFs to Claude's native document API.
No parsing is done here — Claude does the extraction using its vision capabilities.
"""

from __future__ import annotations

import base64
from pathlib import Path


def load_pdf(file_path: str) -> str:
    """Load a PDF file and return its contents as a base64-encoded string.

    The result is passed directly to Claude's messages API as a document,
    allowing Claude to read the PDF natively using its vision capabilities.
    No Python-side parsing occurs — all extraction logic lives in the LLM.

    Args:
        file_path: Absolute or relative path to the PDF file.

    Returns:
        Base64-encoded string of the PDF bytes, ready for the Anthropic API.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file extension is not .pdf.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file, got: '{path.suffix}' ({file_path})")

    with open(path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")
