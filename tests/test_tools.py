"""Phase 0 tool tests.

All tests run without an Anthropic API key. PDF tests use minimal fake PDF bytes.
The full agent integration test uses MockLLMClient with the fixture file.

Run:
    pytest tests/test_tools.py -v
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# PDF tool tests
# ---------------------------------------------------------------------------


def test_load_pdf_raises_on_missing_file() -> None:
    from sophon.tools.pdf import load_pdf

    with pytest.raises(FileNotFoundError, match="PDF not found"):
        load_pdf("nonexistent_file.pdf")


def test_load_pdf_raises_on_wrong_extension(tmp_path: Path) -> None:
    from sophon.tools.pdf import load_pdf

    txt_file = tmp_path / "document.txt"
    txt_file.write_bytes(b"not a pdf")
    with pytest.raises(ValueError, match=r"Expected a .pdf file"):
        load_pdf(str(txt_file))


def test_load_pdf_returns_valid_base64(tmp_path: Path) -> None:
    from sophon.tools.pdf import load_pdf

    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 fake content for testing")

    result = load_pdf(str(pdf_file))

    assert isinstance(result, str)
    decoded = base64.standard_b64decode(result)
    assert decoded == b"%PDF-1.4 fake content for testing"


# ---------------------------------------------------------------------------
# Excel tool tests
# ---------------------------------------------------------------------------


def test_format_btg_template_maps_all_columns() -> None:
    from sophon.tools.excel import BTG_DEBT_COLUMNS, format_btg_template

    raw = [
        {
            "bank": "Itaú BBA",
            "outstanding_amount": 25000,
            "interest_rate": "CDI + 2.50%",
            "maturity_date": "06/2025",
            "product_type": "CCB",
            "collateral": "Recebíveis",
            "amortization": "Bullet",
            "unexpected_field": "should be dropped",
        }
    ]
    result = format_btg_template(raw)

    assert len(result) == 1
    assert set(result[0].keys()) == set(BTG_DEBT_COLUMNS)
    assert "unexpected_field" not in result[0]
    assert result[0]["bank"] == "Itaú BBA"
    assert result[0]["outstanding_amount"] == 25000


def test_format_btg_template_fills_missing_fields_with_none() -> None:
    from sophon.tools.excel import format_btg_template

    raw = [{"bank": "Banco X"}]
    result = format_btg_template(raw)

    assert result[0]["bank"] == "Banco X"
    assert result[0]["outstanding_amount"] is None
    assert result[0]["interest_rate"] is None
    assert result[0]["collateral"] is None


def test_format_btg_template_handles_empty_list() -> None:
    from sophon.tools.excel import format_btg_template

    assert format_btg_template([]) == []


def test_save_to_excel_creates_file(tmp_path: Path) -> None:
    from sophon.tools.excel import format_btg_template, save_to_excel

    raw = [
        {
            "bank": "BTG Pactual",
            "outstanding_amount": 20000,
            "interest_rate": "CDI + 4.00%",
            "maturity_date": "03/2027",
            "product_type": "FIDC",
            "collateral": "Recebíveis",
            "amortization": "Trimestral",
        }
    ]
    formatted = format_btg_template(raw)
    output = str(tmp_path / "output.xlsx")

    result = save_to_excel(formatted, output)

    assert result == output
    assert Path(output).exists()


def test_save_to_excel_creates_parent_dirs(tmp_path: Path) -> None:
    from sophon.tools.excel import format_btg_template, save_to_excel

    output = str(tmp_path / "nested" / "dir" / "output.xlsx")
    save_to_excel(format_btg_template([{"bank": "X"}]), output)

    assert Path(output).exists()


def test_save_to_excel_content_is_readable(tmp_path: Path) -> None:
    import openpyxl

    from sophon.tools.excel import BTG_COLUMN_LABELS, format_btg_template, save_to_excel

    raw = [{"bank": "Santander", "outstanding_amount": 30000}]
    output = str(tmp_path / "test.xlsx")
    save_to_excel(format_btg_template(raw), output)

    wb = openpyxl.load_workbook(output)
    ws = wb.active
    # Header row should contain the Portuguese label
    header_values = [ws.cell(row=1, column=c).value for c in range(1, 8)]
    assert BTG_COLUMN_LABELS["bank"] in header_values
    # First data row should have the bank name
    assert ws.cell(row=2, column=1).value == "Santander"


# ---------------------------------------------------------------------------
# MockLLMClient tests
# ---------------------------------------------------------------------------


def test_mock_client_returns_fixture_text() -> None:
    from sophon.llm import MockLLMClient

    client = MockLLMClient(fixture_path="eval/fixtures/debt_structure_response.json")
    response = client.messages.create(model="claude-sonnet-4-6", max_tokens=4096, messages=[])

    assert response.content[0].text
    parsed = json.loads(response.content[0].text)
    assert "debt_schedule" in parsed
    assert len(parsed["debt_schedule"]) > 0


def test_mock_client_raises_on_missing_fixture() -> None:
    from sophon.llm import MockLLMClient

    client = MockLLMClient(fixture_path="nonexistent/fixture.json")
    with pytest.raises(FileNotFoundError):
        client.messages.create(model="claude-sonnet-4-6", max_tokens=4096, messages=[])


def test_get_llm_client_mock_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    from sophon.llm import MockLLMClient, get_llm_client

    monkeypatch.delenv("SOPHON_MOCK", raising=False)
    client = get_llm_client(mock=True)
    assert isinstance(client, MockLLMClient)


def test_get_llm_client_env_var(monkeypatch: pytest.MonkeyPatch) -> None:
    from sophon.llm import MockLLMClient, get_llm_client

    monkeypatch.setenv("SOPHON_MOCK", "true")
    client = get_llm_client()
    assert isinstance(client, MockLLMClient)


# ---------------------------------------------------------------------------
# Full agent integration test (mock — no API key)
# ---------------------------------------------------------------------------


def test_debt_structure_agent_returns_valid_structure(tmp_path: Path) -> None:
    from sophon.agents.debt_structure import debt_structure_agent
    from sophon.llm import MockLLMClient
    from sophon.state import SophonState

    # Minimal fake PDF (real agent would send a real PDF to Claude)
    pdf_file = tmp_path / "debt_schedule.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 fake")

    state: SophonState = {
        "user_request": "Extract debt structure",
        "plan": [],
        "plan_approved": True,
        "current_step": 0,
        "agent_results": {},
        "critic_feedback": "",
        "critic_iteration": 0,
        "final_output": {},
        "errors": [],
        "metadata": {"deal_id": "test-001", "input_file": str(pdf_file)},
    }

    client = MockLLMClient(fixture_path="eval/fixtures/debt_structure_response.json")
    result = debt_structure_agent(state, client=client)

    assert "agent_results" in result
    ds = result["agent_results"]["debt_structure"]
    assert "raw" in ds
    assert "formatted" in ds
    assert "flags" in ds
    assert isinstance(ds["raw"], list)
    assert len(ds["formatted"]) == len(ds["raw"])
    # All formatted rows must have the BTG columns
    from sophon.tools.excel import BTG_DEBT_COLUMNS
    for row in ds["formatted"]:
        assert set(row.keys()) == set(BTG_DEBT_COLUMNS)


def test_debt_structure_agent_no_errors_on_valid_fixture(tmp_path: Path) -> None:
    from sophon.agents.debt_structure import debt_structure_agent
    from sophon.llm import MockLLMClient
    from sophon.state import SophonState

    pdf_file = tmp_path / "debt.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 fake")

    state: SophonState = {
        "user_request": "Extract debt",
        "plan": [],
        "plan_approved": True,
        "current_step": 0,
        "agent_results": {},
        "critic_feedback": "",
        "critic_iteration": 0,
        "final_output": {},
        "errors": [],
        "metadata": {"deal_id": "test-002", "input_file": str(pdf_file)},
    }

    client = MockLLMClient(fixture_path="eval/fixtures/debt_structure_response.json")
    result = debt_structure_agent(state, client=client)

    # Should not produce errors on a clean fixture
    assert "errors" not in result or result.get("errors") == []
