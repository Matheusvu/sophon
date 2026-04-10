# Sophon v2 — Detailed Build Order

Each phase is broken into sub-problems. Each sub-problem has a deliverable and a test.
NEVER advance to the next sub-problem until the current one passes its test.

---

## Phase 0: Tooling Foundation
*Goal: The tools work on real data. No LLM involved yet.*

### 0A — PDF extraction proof-of-concept
- **Sub-problem**: Can pdfplumber extract a debt table from a real PDF?
- **Deliverable**: `sophon/tools/pdf.py` → `extract_table_from_pdf()`
- **Test**: Script/notebook that extracts from 3 different real PDFs and prints results
- **Risk**: HIGH — if this doesn't work, everything downstream changes

### 0B — Excel output
- **Sub-problem**: Can openpyxl write extracted data to BTG template format?
- **Deliverable**: `sophon/tools/excel.py` → `save_to_excel()`
- **Test**: Takes hardcoded debt data → produces a valid .xlsx file
- **Risk**: LOW

### 0C — Format transformer
- **Sub-problem**: Can raw extracted data be mapped to BTG column names?
- **Deliverable**: `sophon/tools/excel.py` → `format_btg_template()`
- **Test**: Takes raw pdfplumber output → returns dict with BTG columns
- **Risk**: MEDIUM — depends on how messy real data is

### 0D — Tool test suite
- **Sub-problem**: Do all tools pass on 5+ real inputs?
- **Deliverable**: `tests/test_tools.py` with pytest tests
- **Test**: `pytest tests/test_tools.py -v` → all green
- **GATE**: DO NOT proceed to Phase 1 until tools are solid

---

## Phase 1: First Agent (no graph)
*Goal: ONE agent works end-to-end. Still no LangGraph.*

### 1A — LLM + tool calling proof-of-concept
- **Sub-problem**: Can Claude call extract_table_from_pdf via bind_tools?
- **Deliverable**: `notebooks/debt_structure_prototype.ipynb`
- **Test**: Notebook cell that sends a prompt + tool, LLM calls tool, returns result
- **Risk**: MEDIUM — tool calling reliability varies by prompt

### 1B — Prompt iteration
- **Sub-problem**: What prompt structure gets the best extraction results?
- **Deliverable**: `sophon/prompts/agents/debt_structure.txt` (iterated version)
- **Test**: Try prompt on 5 files in notebook, document what works
- **Risk**: MEDIUM — this is where most iteration happens

### 1C — Agent function
- **Sub-problem**: Package the working notebook logic into the agent contract
- **Deliverable**: `sophon/agents/debt_structure.py`
- **Test**: `python -m eval.runner --agent debt_structure --file {test_file}` → valid output
- **Risk**: LOW — just packaging what already works from 1A/1B

### 1D — Batch eval baseline
- **Sub-problem**: How does the agent perform across ALL test files?
- **Deliverable**: First eval CSV in `eval/results/`
- **Test**: `python -m eval.harness --agent debt_structure` → prints approval rate
- **GATE**: Approval rate >60% to proceed. Iterate on prompt if not.

---

## Phase 2: Critic Loop (still no graph)
*Goal: Automated quality checking. Agent + critic as two function calls, NOT LangGraph.*

### 2A — Critic function standalone
- **Sub-problem**: Can a separate LLM call evaluate agent output?
- **Deliverable**: `sophon/critic.py` → `run_critic()` function
- **Test**: Pass known-good output → returns APPROVED. Pass known-bad → returns feedback.
- **Risk**: MEDIUM — critic prompt design matters

### 2B — Retry logic as a plain function
- **Sub-problem**: If critic rejects, can the agent re-run with feedback and improve?
- **Deliverable**: `sophon/critic.py` → `run_with_critic_loop()` function
- **Test**: Script: agent → critic → agent (with feedback) → critic. Max 3 loops.
- **Risk**: LOW — just a while loop, NOT LangGraph yet

### 2C — Eval with critic loop
- **Sub-problem**: Does the critic loop improve batch eval approval rate?
- **Deliverable**: Updated eval CSV
- **Test**: Compare with Phase 1D baseline
- **GATE**: Approval rate >80% to proceed.

---

## Phase 3: Second and Third Agents
*Goal: Prove the pattern repeats. Two more agents, same approach.*

### 3A — cap_table agent
- Repeat Phase 0+1 pattern for cap_table
- Tools: likely same PDF extraction + new format logic
- **Deliverable**: Working agent + eval baseline

### 3B — company_overview agent
- Repeat Phase 0+1 pattern for company_overview
- Tools: web_search + read_file (different tool set — validates contract generality)
- **Deliverable**: Working agent + eval baseline

### 3C — Agent registry
- **Sub-problem**: Can all 3 agents be registered and run via a common interface?
- **Deliverable**: `sophon/agents/__init__.py` → `AGENT_REGISTRY` dict
- **Test**: `python -m eval.harness --all` → runs all 3 agents
- **GATE**: All 3 agents >70% approval rate

---

## Phase 4: Minimal Graph
*Goal: Wire agents together with LangGraph. Simplest possible graph first.*

### 4A — Two-node graph
- **Sub-problem**: Can LangGraph run agent → critic as a StateGraph?
- **Deliverable**: `sophon/graph.py` with minimal 2-node graph
- **Test**: Hardcoded request → runs 1 agent via graph → output correct
- **Risk**: LOW — LangGraph is well-documented, this is the easy part

### 4B — Conditional retry edge
- **Sub-problem**: Can the graph retry an agent based on critic feedback?
- **Deliverable**: Updated `graph.py` with conditional edge
- **Test**: Input that critic rejects → graph retries → passes or hits max

### 4C — Dispatcher + multi-agent
- **Sub-problem**: Can the graph run 3 agents in sequence via a dispatcher?
- **Deliverable**: Updated `graph.py` with dispatcher node
- **Test**: Request requiring all 3 agents → all execute in order

---

## Phase 5: Orchestrator + Human-in-the-Loop
*Goal: Dynamic plan generation and approval gate.*

### 5A — Orchestrator node
- **Sub-problem**: Can an LLM read agent_graph.yaml and generate a plan?
- **Deliverable**: `sophon/orchestrator.py`
- **Test**: User request → returns valid JSON plan with correct agent ordering

### 5B — Human approval checkpoint
- **Sub-problem**: Can the graph pause for approval and resume?
- **Deliverable**: Updated `graph.py` with interrupt_before + MemorySaver
- **Test**: Graph pauses → print plan → approve via CLI → execution continues

### 5C — End-to-end integration
- **Sub-problem**: Full flow: request → plan → approve → agents → critic → output
- **Deliverable**: `python -m sophon.main --request "..."` works end to end
- **Test**: Run 3 different requests → all produce complete outputs
- **GATE**: This is the v2.0 milestone.

---

## Phase 6: Remaining Agents
*Goal: Fill out the roster. Each follows the proven Phase 0→1 pattern.*

- 6A: financial_highlights
- 6B: comparables
- 6C: covenant_review
- 6D: document_checker
- 6E: financial_extraction (upgrade from FSA)

Each: tools → notebook → prompt → agent → eval → wire into graph

---

## Phase 7: Assembly + Output

### 7A — Assembler function
- Given all agent_results → produce structured discussion memo
- **Test**: Pass mock results → get formatted output

### 7B — Credit memo assembly
- Extended format for credit memo
- **Test**: Full pipeline → complete memo document

---

## Phase 8: Hardening + Deployment

- 8A: Error handling and logging
- 8B: PostgreSQL checkpointer (replace MemorySaver)
- 8C: FastAPI wrapper
- 8D: Internal deployment at BTG
