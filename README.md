# Enterprise AI Agent Platform

An open-source enterprise agent workflow built with **Python, LangGraph, FastAPI, OpenAI-compatible LLM APIs, ChromaDB, RAG, and the Model Context Protocol (MCP)**.

The platform plans multi-step tasks, selects permitted tools, retrieves internal knowledge, performs bounded calculations, and returns structured execution traces. It also includes request-level **Shadow Mode**, a configurable **Human Approval Gate**, repository-local `SKILL.md` instructions, and an evaluation/test suite.

> This repository is a fork and further development of the upstream project by **Fariya Rafat**. Upstream attribution and the original MIT license are preserved. Additional changes should be documented as separate contributions.

## Highlights\n\n**Platform version:** 2.1.0

- **LangGraph orchestration** with structured LLM-generated plans.
- **RAG** over enterprise documents using ChromaDB and sentence-transformer embeddings.
- **MCP client/server** boundary for document search and calculator tools.
- **Tool allowlists** checked before execution.
- **Shadow Mode** to record proposed tool calls without executing them.
- **Human approval gate** for configured tools; unapproved calls are blocked and returned as pending approvals.
- **SKILL.md** operating instructions loaded into the planning prompt.
- **Context-window control** that bounds serialized context included in prompts.
- **Safe calculator** based on a restricted Python AST grammar (no `eval`).
- **Structured traces and logging**, evaluation metrics, pytest tests, GitHub Actions, and Docker support.

## Architecture

```text
                         +----------------------+
                         |      User Task       |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         | Input Guardrails     |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         | LangGraph Planner    |
                         | + SKILL.md guidance  |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         | Tool Permission Check|
                         +----------+-----------+
                                    |
                   +----------------+----------------+
                   |                |                |
                   v                v                v
             Shadow Mode      Approval Gate     Tool Execution
             (simulate)       (block/allow)      (local or MCP)
                   |                |                |
                   +----------------+----------------+
                                    |
                                    v
                         +----------------------+
                         | Evidence + Trace     |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         | Grounded Synthesis    |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         | Output Validation     |
                         +----------------------+
```

## Repository layout

```text
app/
  agent/
    graph.py                 # LangGraph nodes and routing
    skills.py                # Safe, bounded SKILL.md loader
    state.py                 # Typed workflow state
  api/
    routes.py                # FastAPI endpoints
  guardrails/
    security.py              # Input, output and permission checks
  llm/
    client.py                # LLM client
    prompts.py               # Planner and synthesis instructions
  mcp/
    client.py                # MCP stdio client
  observability/
    logging.py               # Structured logging
  rag/
    store.py                 # ChromaDB document store
  tools/
    registry.py              # Calculator, research and retrieval tools
  config.py
  main.py
  models.py
evaluation/
  dataset.json
  run_evaluation.py
mcp_server/
  server.py
sample_data/
  employee_policy.txt
skills/
  enterprise-operations/
    SKILL.md                  # Reviewed operational instructions
tests/
.github/workflows/ci.yml
Dockerfile
docker-compose.yml
requirements.txt
```

## Quick start

### 1. Clone your fork

```bash
git clone https://github.com/mdkaif0611/enterprise-ai-agent-platform.git
cd enterprise-ai-agent-platform
```

### 2. Create and activate a virtual environment

**Windows CMD:**

```cmd
python -m venv .venv
.venv\Scripts\activate
```

**PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment

Copy `.env.example` to `.env` and add your own API key.

**Windows CMD:**

```cmd
copy .env.example .env
```

**PowerShell:**

```powershell
Copy-Item .env.example .env
```

Set the following values in `.env`:

```env
OPENAI_API_KEY=your_api_key
OPENAI_MODEL=gpt-4o-mini
CHROMA_PATH=./data/chroma
LOG_LEVEL=INFO
MAX_TOOL_CALLS=5
MAX_CONTEXT_CHARS=6000
MCP_ENABLED=true
APPROVAL_REQUIRED_TOOLS=research
```

Never commit `.env` or expose API keys in source code. `.env` is ignored by Git.

### 5. Run the API

```bash
uvicorn app.main:app --reload
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

At startup, the sample employee policy is indexed if it has not already been indexed.

## API examples

### Run a normal agent task

```json
{
  "task": "According to the employee policy, how many annual leave days correspond to 3 months of a 20-day yearly allowance?",
  "session_id": "demo-session",
  "allowed_tools": ["document_search", "calculator"],
  "shadow_mode": false,
  "approved_tools": []
}
```

Send this JSON to `POST /agent/run`.

### Run in Shadow Mode

Set `"shadow_mode": true`. The planner still creates a plan, but **no tool is invoked**. Proposed calls are returned with `"execution_mode": "shadow"` and `"executed": false`.

Shadow Mode is useful for reviewing proposed agent behavior before enabling execution.

### Human approval gate

Configure tools requiring approval with the comma-separated `APPROVAL_REQUIRED_TOOLS` environment variable. The default is `research`.

If a planned tool requires approval and is not included in `approved_tools`, the platform blocks it and returns it in `pending_approvals`.

For an approved request, explicitly include the tool in both `allowed_tools` and `approved_tools`. Approval is request-level in this demo implementation; it is not a persistent approval workflow or identity-management system.

### Ingest an enterprise document

Use `POST /documents/ingest` with a UTF-8 text file. The current upload endpoint has a 2 MB limit.

### Search indexed documents

```json
{
  "query": "employee leave policy",
  "k": 4
}
```

Send this JSON to `POST /documents/search`.

## MCP integration

The MCP server exposes two tools:

- `search_enterprise_documents`
- `calculate`

The agent's MCP client starts the local server as a subprocess over stdio when `MCP_ENABLED=true`.

Run the server manually:

```bash
python -m mcp_server.server
```

## Guardrails and execution controls

- Input checks include basic prompt-injection pattern detection.
- Tool allowlists are checked before a tool is invoked.
- The calculator accepts a restricted arithmetic AST only; it does not evaluate arbitrary Python.
- Numeric literals, exponent size, expression length, and expression nesting are bounded.
- Shadow Mode simulates tool calls without execution.
- Configured approval-required tools fail closed when approval is absent.
- Context included in the planner prompt is capped by `MAX_CONTEXT_CHARS`.
- Uploaded text documents are limited to 2 MB.

These are demonstration safeguards, not a complete production security boundary. Production deployments should add authentication, authorization, durable approval records, rate limits, secrets management, and security review.

## Evaluation and tests

Run the evaluation harness:

```bash
python -m evaluation.run_evaluation
```

Run tests:

```bash
pytest -q
```

The test suite covers routing, prompt-injection checks, tool permissions, calculator safety, Shadow Mode, approval blocking, and skill loading.

## Docker

```bash
docker compose up --build
```

The API is available at `http://localhost:8000`.

## Configuration reference

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | empty | LLM provider key |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model name |
| `CHROMA_PATH` | `./data/chroma` | Persistent vector-store directory |
| `LOG_LEVEL` | `INFO` | Application log level |
| `MAX_TOOL_CALLS` | `5` | Maximum tool steps per run |
| `MAX_CONTEXT_CHARS` | `6000` | Maximum serialized context sent to the planner |
| `MCP_ENABLED` | `true` | Route supported tools through MCP |
| `APPROVAL_REQUIRED_TOOLS` | `research` | Comma-separated tools requiring explicit request approval |

## Roadmap

Potential future work (not represented as completed functionality):

- Durable approval/resume workflows backed by a database.
- Authentication and role-based access control.
- Langfuse or LangSmith tracing integration.
- PDF/DOCX ingestion and document-level access controls.
- Redis-backed conversation memory.
- More robust offline evaluation and LLM-as-a-judge scoring.
- Production web-search provider and retry/circuit-breaker policies.

## Attribution

- **Upstream project author:** Fariya Rafat — [GitHub](https://github.com/FariyaRafat)
- **Upstream repository:** [enterprise-ai-agent-platform](https://github.com/FariyaRafat/enterprise-ai-agent-platform)
- **Fork maintainer / additional contributor:** Md Kaif — [GitHub](https://github.com/mdkaif0611)

The upstream MIT license and copyright notice are retained. See [LICENSE](LICENSE).

## License

MIT License. See the [LICENSE](LICENSE) file for the full terms.
