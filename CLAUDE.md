# Sophon v2 — Multi-Agent Orchestration for Credit Analysis

## What This Is

Sophon v2 is a LangGraph-based multi-agent system that automates mechanical credit analysis work at BTG Pactual's Credit & Securitization (C&S) team. Analysts currently spend ~50 min/hour on data extraction and formatting; Sophon restructures this to ~5 min mechanical, ~55 min high-judgment work.

## Architecture (4 Layers)

```
State  →  Tools  →  Agents  →  Graph
(data)    (hands)   (brains)   (wiring)
```

- **State** (`sophon/state.py`): Single `SophonState` TypedDict. Data flows down, control flows up. Agents read/write state, never call each other.
- **Tools** (`sophon/tools/`): Plain Python functions with `@tool` decorator. One function = one action. Stateless. No access to SophonState.
- **Agents** (`sophon/agents/`): Functions that receive state → call LLM with bound tools → return partial state update. All follow identical contract.
- **Graph** (`sophon/graph.py`): LangGraph StateGraph wiring. Controls flow, conditional routing, human-in-the-loop via `interrupt_before`.

## Key Files

```
sophon/
├── state.py              # SophonState TypedDict
├── graph.py              # Main LangGraph StateGraph
├── orchestrator.py       # Plan generation from agent_graph.yaml
├── critic.py             # Critic node + retry logic (max 3 iterations)
├── agent_registry.py     # Loads agent config from YAML
├── tools/                # One file per tool domain
│   ├── pdf.py            # extract_table_from_pdf, parse_financial_pdf
│   ├── excel.py          # save_to_excel, format_btg_template
│   ├── web.py            # web_search, fetch_page
│   └── files.py          # read_file, classify_document
├── agents/               # One file per agent
│   ├── debt_structure.py
│   ├── financial_extraction.py
│   ├── cap_table.py
│   ├── company_overview.py
│   ├── financial_highlights.py
│   ├── comparables.py
│   ├── covenant_review.py
│   └── document_checker.py
├── prompts/              # Text files only — never put prompts in code
│   ├── orchestrator.txt
│   ├── critic.txt
│   └── agents/           # One prompt per agent
├── eval/                 # Development-only evaluation harness
│   ├── harness.py
│   ├── datasets/         # 10+ real files per agent for testing
│   └── results/
└── config/
    └── agent_graph.yaml  # Agent relationships, tools, dependencies
```

## Tech Stack

- **Orchestration**: LangGraph (Python) — StateGraph, conditional edges, interrupt_before
- **LLM**: Anthropic Claude Sonnet (primary) via `ChatAnthropic`
- **Tool calling**: LangChain `@tool` decorator + `llm.bind_tools()`
- **PDF**: pdfplumber + camelot-py
- **Excel**: openpyxl
- **Checkpointing**: MemorySaver (dev) → PostgreSQL (prod)
- **API**: FastAPI (Phase 7 only)
- **Config**: YAML files for agent graph and relationships

## Commands

```bash
# Run a single agent on a single file (quick sanity check)
python -m eval.runner --agent debt_structure --file eval/datasets/debt_structure/company_a.pdf

# Batch eval: all files in dataset, parallel, with critic
python -m eval.harness --agent debt_structure --workers 3

# Batch eval without critic (faster, error-check only)
python -m eval.harness --agent debt_structure --no-critic

# Compare two eval runs (before/after prompt change)
python -m eval.compare eval/results/debt_structure_old.csv eval/results/debt_structure_new.csv

# Run all agents that have datasets
python -m eval.harness --all

# Prototype in notebook
jupyter notebook notebooks/debt_structure_prototype.ipynb

# Run full graph (dev mode)
python -m sophon.main --request "Build discussion memo for Company X"

# Unit + integration tests
pytest tests/ -v

# Lint & type check
ruff check sophon/ eval/
mypy sophon/ --strict
```

## Code Style

- Python 3.11+. Type hints on ALL functions. No `Any` types.
- Use `TypedDict` for state, not dataclasses or Pydantic (LangGraph convention).
- Tools are plain functions with `@tool`. One function = one action. Never combine actions.
- Agents follow the exact contract in `.claude/skills/agent-pattern/SKILL.md`. No exceptions.
- Prompts live in `prompts/` as `.txt` files. Never hardcode prompts in Python.
- YAML for config. Never encode agent relationships in code.
- Prefer functions over classes. Classes over frameworks. Only add abstraction when the simpler option fails.

## Critical Rules

1. **Divide and conquer.** Read `.claude/skills/divide-and-conquer/SKILL.md`. Never build two new things at once. Each sub-problem must be testable in isolation.
2. **Risk-first.** Build the highest-risk piece first (tools > agents > graph). The graph is the EASY part.
3. **Never have agents call each other directly.** The graph controls flow. Agents are leaf nodes.
4. **Tools never access SophonState.** They receive arguments, return results.
5. **Critic sees only the output**, never the agent's internal context. Forces objective evaluation.
6. **Max 3 critic iterations.** After 3, move to next step regardless.
7. **State fields are additive.** Agents append to lists, never overwrite.
8. **Test in isolation first.** No agent goes into the graph until it works standalone with 5+ real inputs.
9. **Don't build UI.** Backend only. CLI or notebook interface.
10. **Don't abstract early.** 8 agents, not 800. Write concrete functions.
11. **Make it work, make it right, make it fast.** In that order. Notebooks first, then contracts, then optimization.

## Domain Context

Read `.claude/skills/cns-process/SKILL.md` for the full C&S deal lifecycle.
Key insight: information is created once and reused/reformatted at every phase.
Nova Operação email → Discussion Memo → Credit Memo → Legal Documents.
Each stage adds detail but the core data is the same. This downstream transformation pattern is exactly what Sophon automates.

## Development Philosophy

Read `.claude/skills/divide-and-conquer/SKILL.md` before starting ANY work.
Never build two things at once. Each sub-problem must be buildable and testable in a single session.
Build the highest-risk piece first (tools > agents > graph). The graph is the EASY part.
Use `/next-step` to determine what sub-problem to work on.

## Build Order (Summary)

Detailed sub-problems for each phase: `docs/BUILD_ORDER.md`

| Phase | Goal | Gate |
|-------|------|------|
| 0 | Tools work on real data (no LLM) | `pytest tests/test_tools.py` all green |
| 1 | ONE agent works end-to-end (no graph) | >60% eval approval |
| 2 | Critic loop improves output (still no graph) | >80% eval approval |
| 3 | Two more agents prove pattern repeats | All 3 agents >70% |
| 4 | Minimal LangGraph wiring | Graph runs 3 agents in sequence |
| 5 | Orchestrator + human approval | End-to-end with plan approval |
| 6 | Remaining agents | All agents >70% |
| 7 | Assembly into deliverables | Produces discussion memo |
| 8 | Hardening + deployment | FastAPI + PostgreSQL |
