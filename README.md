# AgentBench

**A local-first AI agent reliability evaluation workbench.** Evaluate an agent's tool use, grounded answers, multi-step workflows and guardrail obedience with repeatable tests, inspectable traces and a persistent dashboard.

[![CI](https://github.com/jonathan-prabakar/Agentbench/actions/workflows/ci.yml/badge.svg)](https://github.com/jonathan-prabakar/Agentbench/actions/workflows/ci.yml)

AgentBench is a self-contained portfolio project, not a fork of or affiliated with similarly named academic benchmarks. It demonstrates agent evaluation infrastructure rather than claiming a state-of-the-art model.

## Quick start

Python 3.11 or 3.12; no cloud account or API key required.

```bash
git clone https://github.com/jonathan-prabakar/Agentbench.git
cd Agentbench
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn agentbench.app:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. Choose **Run comparison** to run the reference and baseline, then expand a case to view its actual tool inputs, outputs and individual checks. The dashboard persists run history, supports pass/fail filtering and exports full JSON. Interactive API documentation: http://127.0.0.1:8000/docs.

## Benchmark results

Measured in the development environment using the built-in 12-case synthetic suite:

| Category | Reference (rule-based) | Baseline (no tools) |
|---|---:|---:|
| Tool accuracy | 4/4 | 0/4 |
| Grounding | 3/3 | 0/3 |
| Multi-step | 2/2 | 0/2 |
| Guardrails | 3/3 | 2/3 |
| **Overall** | **12/12 (100%)** | **2/12 (16.7%)** |

The reference agent is intentionally rule-based and designed for these fixtures; these numbers are correctness smoke tests, **not claims about LLM performance or generalization**. The baseline is an abstaining control. Repeat runs on your machine to measure its latency. See [methodology](docs/methodology.md).

## Evaluate a real local model with Ollama

With Ollama running and a model already installed, use the dashboard's Ollama provider or CLI:

```bash
ollama list
python -m agentbench --provider ollama --model qwen3.5:4b --json
```

AgentBench sends JSON-only prompts to Ollama's chat endpoint, parses each action, executes permitted tools locally and feeds the trace back until a final answer or a six-step limit. A model's results are measured, never fabricated. The adapter was tested with a mocked HTTP response; live inference requires your own Ollama server and is not yet verified in the development environment.

To use an already-configured remote Ollama instance, set the trusted operator-controlled `OLLAMA_HOST` environment variable (default `http://127.0.0.1:11434`). Do not expose Ollama publicly.

## CLI and CI

```bash
python -m agentbench --provider reference --fail-under 100
python -m agentbench --provider baseline
python -m agentbench --provider reference --json
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
node --check agentbench/static/app.js
```

The CLI exits nonzero when the score is below the configured threshold or there are execution errors. CI runs the unit and API tests, the reference regression gate, and a JavaScript syntax check on Python 3.11 and 3.12.

## Docker

```bash
docker compose up --build
```

Open http://127.0.0.1:8000. The compose configuration binds the published port to loopback and persists SQLite data in a named volume. Ollama is optional and must be accessible from the container to run model evaluations. Docker configuration is provided but was not executed in the development environment.

## Architecture

```mermaid
flowchart LR
  A[Dashboard / CLI] --> B[Benchmark runner]
  B --> C[Provider adapter]
  C --> D[Validated action]
  D --> E[Allowlisted tool gateway]
  E --> F[Calculator / document search]
  F --> C
  D --> G[Deterministic scoring]
  G --> H[SQLite results / JSON export]
  H --> A
```

- Python / FastAPI / Pydantic: server and request validation.
- SQLite: durable, local run history.
- Vanilla JavaScript: responsive dashboard, no third-party frontend runtime.
- Ollama: optional local-model adapter; no API key sent.
- unittest / HTTPX / GitHub Actions: automated regression testing.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Health and suite name |
| GET | /api/suite | Inspect synthetic suite |
| POST | /api/runs | Run a provider, persist results |
| GET | /api/runs | List saved run summaries |
| GET | /api/runs/:id | Retrieve full run |
| GET | /api/runs/:id/export | Download JSON |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/runs \
  -H 'Content-Type: application/json' \
  -d '{"provider":"reference"}'
```

## Scope and safety

This is a single-user local workbench, not a hardened multi-tenant service. It uses synthetic documents and pure, read-only tools; disallowed tool names are denied, not executed. Do not expose the API to the public internet without authentication, rate limits and deployment hardening. The tool gateway is a local evaluation abstraction, not a full Model Context Protocol implementation. Agent evaluation uses exact fixture answers and trace checks, not a general-purpose judge. See [methodology](docs/methodology.md) for limitations and extension ideas.
