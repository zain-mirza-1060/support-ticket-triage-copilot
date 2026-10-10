# Product Support Copilot

> AI triage that decides whether to respond, clarify, or escalate support tickets, grounded in vetted knowledge.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-Starter-3178C6?logo=typescript&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-22-5FA04E?logo=nodedotjs&logoColor=white)
![Anthropic](https://img.shields.io/badge/Anthropic-Claude-D97757?logo=anthropic&logoColor=white)
![asyncio](https://img.shields.io/badge/asyncio-concurrent-4B8BBE)
![Ruff](https://img.shields.io/badge/Ruff-lint-D7FF64?logo=ruff&logoColor=black)

## Overview

Product Support Copilot is a prototype that helps a support expert triage incoming tickets. Each ticket flows through a pipeline that analyzes it, gathers relevant knowledge, active incidents and service ownership in parallel, filters out unsafe documentation, and then makes a clear call: **respond**, **clarify**, or **escalate**.

The decision step is pluggable. A deterministic rules engine works fully offline, while an optional LLM decision engine built on the Anthropic API applies a strict output format and safety-first rules. Everything runs locally against JSON fixtures and a mock model by default, so no credentials are needed to try it. The project includes a broad Python test suite and a parallel TypeScript starter.

## Features

- **End-to-end orchestration** — A single pipeline (analyze, aggregate, filter, decide, build response) with a safe fallback that escalates if any step fails.
- **Ticket analysis** — Extracts the affected area, keywords and a clarity assessment from each ticket.
- **Parallel context aggregation** — Async gathering of knowledge docs, active incidents and the owning service team via a tools interface.
- **Knowledge filtering** — Removes deprecated, draft, restricted or conflicting documents so only approved knowledge informs a decision.
- **Rules-based decision engine** — Deterministic respond / clarify / escalate decisions driven by incidents, knowledge conflicts and ticket clarity.
- **LLM decision engine** — Prompted triage with a strict output format and safety-first rules.
- **Claude integration** — An async Anthropic client wrapper behind a `LanguageModel` protocol, plus a mock model for offline use.
- **Response and evidence builder** — Generates the reply message and cites the evidence sources behind it.
- **TypeScript starter (partial)** — Initial equivalent with tools, a mock model, a demo and a basic test.

## Architecture

The system is a modular pipeline with pluggable tools and models. An orchestrator drives each stage, tools read from JSON fixtures, and the decision and response stages can use either a rules engine or a language model.

```mermaid
flowchart LR
    n_ticket(["Support Ticket"])
    subgraph sg2["Backend"]
        n_copilot["Orchestrator (copilot.py)"]
        n_analyzer["Ticket Analyzer"]
        n_aggregator["Context Aggregator"]
        n_filter["Knowledge Filter"]
        n_engine["Decision Engine (rules / LLM)"]
        n_llm["Claude API / Mock Model"]
        n_builder["Response Builder"]
    end
    subgraph sg3["Data"]
        n_fixtures[("JSON Fixtures (tickets, knowledge, incidents, ow")]
    end
    n_ticket -->|submit| n_copilot
    n_copilot -->|analyze| n_analyzer
    n_copilot -->|gather context| n_aggregator
    n_aggregator -->|search docs, incidents, owner| n_fixtures
    n_copilot -->|filter docs| n_filter
    n_copilot -->|decide| n_engine
    n_engine -->|LLM reasoning| n_llm
    n_copilot -->|build message| n_builder
    n_builder -->|generate message| n_llm
```

### How it works

1. A ticket is submitted to the orchestrator (`copilot.py`).
2. The analyzer classifies the ticket and estimates its clarity.
3. The context aggregator asynchronously fetches knowledge docs, active incidents and the service owner from the fixtures.
4. The knowledge filter drops deprecated, draft, restricted or conflicting docs.
5. The decision engine (rules or LLM) chooses respond, clarify or escalate.
6. The response builder writes the message and attaches evidence.
7. Any failure along the way falls back to escalation.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.11, TypeScript |
| Concurrency | asyncio |
| LLM | Anthropic Claude API (optional), mock model |
| Runtime (starter) | Node.js 22 (`node:test`) |
| Testing | unittest |
| Tooling | Ruff |
| Data | JSON fixtures |

## Project Structure

```
staff-ai-enablement-support-copilot-starter/
├── fixtures/            # tickets, knowledge, incidents, ownership JSON
├── python/
│   ├── support_copilot/ # copilot, analyzer, context_aggregator,
│   │                    # knowledge_filter, decision_engine,
│   │                    # llm_decision_engine, claude_model,
│   │                    # mock_model, response_builder, tools
│   ├── tests/           # unit and integration tests
│   ├── demo_context_aggregator.py
│   ├── demo_llm_decision.py
│   └── .env.example
├── typescript/
│   ├── src/             # supportCopilot, tools, mockModel, demo
│   └── tests/
└── ARCHITECTURE.md
```

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 22.18+ (for the TypeScript starter)
- Optional: an `ANTHROPIC_API_KEY` and the `anthropic` package for the LLM engine

### Installation

```bash
git clone https://github.com/zain-mirza-1060/support-ticket-triage-copilot.git
cd support-ticket-triage-copilot/staff-ai-enablement-support-copilot-starter/python
pip install anthropic  # optional, only for Claude
```

### Environment Variables

Copy `python/.env.example` to `.env` if you want to customize anything. All variables are optional.

| Variable | Description | Required |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | Anthropic API key for `ClaudeModel` | No |
| `OPENAI_API_KEY` | Alternative LLM key (listed in the example file) | No |
| `ENVIRONMENT` | `development`, `staging` or `production` | No |
| `LOG_LEVEL` | Log verbosity | No |
| `SLACK_BOT_TOKEN` | Future Slack integration (commented out) | No |

### Running locally

```bash
cd staff-ai-enablement-support-copilot-starter/python
python3 -m support_copilot.demo
python3 demo_context_aggregator.py
python3 demo_llm_decision.py   # LLM decision engine demo

# TypeScript starter
cd ../typescript && npm run demo
```

The default run uses fixtures and a mock model, so no credentials are required.

### Running tests

```bash
cd staff-ai-enablement-support-copilot-starter/python
python3 -m unittest discover -s tests

# TypeScript starter
cd ../typescript && npm test
```

## Usage

Run the demo to see tickets from the fixtures triaged end to end:

```bash
python3 -m support_copilot.demo
```

Each ticket produces a decision (respond, clarify or escalate), a drafted message and the evidence sources behind it. To use Claude for the decision step, set `ANTHROPIC_API_KEY` and run `demo_llm_decision.py`. See `python/LLM_DECISION_ENGINE_GUIDE.md` and `python/SETUP_LLM_API.md` for details.

## Roadmap

- [ ] Jira, Slack and Notion integrations (currently only noted as future config in `.env.example`)

## License

Released under the MIT License, see [LICENSE](LICENSE).
