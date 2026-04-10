# Sophon v2

Multi-Agent Orchestration Framework for Credit Analysis at BTG Pactual C&S.

## What It Does

Sophon decomposes multi-step credit analysis workflows into parallel tasks, assigns specialized agents, presents a plan for human approval, then executes. Each agent extracts data from unstructured documents (PDFs, spreadsheets) and formats them into BTG templates.

**Business case**: Analysts spend ~50 min/hour on mechanical data extraction. Sophon restructures this to ~5 min mechanical, ~55 min high-judgment work.

## Architecture

```
User Request → Orchestrator → [Plan] → Human Approval → Dispatcher → Agents → Critic → Assembly
```

Four layers: **State** (typed data) → **Tools** (functions) → **Agents** (LLM + tools) → **Graph** (LangGraph wiring)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Set API keys
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY
```

## Development

This project is designed for development with [Claude Code](https://code.claude.com). The `.claude/` directory contains skills and commands that provide domain context.

```bash
# Create a new agent
/new-agent financial_highlights

# Run evaluation
/eval-agent debt_structure
```

## Status

Phase 1 — Foundation. See `CLAUDE.md` for build order.

---

*CNS — April 2026 — Confidential*
