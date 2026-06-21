[English](README.md) · [Русский](README.ru.md)

# report-agent

Many agents work together to write a data report over a data mart (postgresql, star schema).

 You give a topic. The agents then collect metrics with sql (read-only). They write a markdown report with conclusions and ideas. A separate agent checks every number in the report against the data.

A state graph on langgraph runs the agents. It has a self-correction loop to catch hallucinations (made-up numbers). Every run is traced in langfuse.

## Contents

- [Architecture](#architecture)
- [Stack](#stack)
- [Data](#data)
- [Example run](#example-run)
- [Measurements](#measurements)
- [Security](#security)
- [Tracing](#tracing)
- [Configuration](#configuration)
- [Notes](#notes)

## Architecture

### Agent interaction sequence diagram

![sequence](docs/sequence.en.png)

Agents:
- **planner** (`report_agent/agents/planner.py`) makes the report plan from the topic and schema: 4-6 metrics, each with an sql query;
- **analyst** (`report_agent/agents/analyst.py`) runs the sql for each metric in read-only mode and collects facts (numbers, tables);
- **writer** (`report_agent/agents/writer.py`) writes the markdown report using only the facts, and rewrites it when it gets feedback;
- **factchecker** (`report_agent/agents/factchecker.py`) takes the numbers from the report and checks them against the facts; if a number is not in the data, the report goes back for a rewrite.

### Graph in `report_agent/orchestrator.py`

The nodes are the agents. The conditional edges make the loop (dashed lines — conditional steps): while the report still has ungrounded numbers and there are attempts left, it gets rewritten.

![state graph](docs/graph.png)

## Stack

python, postgresql, anthropic api, langgraph, langfuse.

## Data

**Star schema:** the fact `fact_sales` + dimensions `dim_date`, `dim_customer`, `dim_product`, `dim_store`.

Filled with fake (synthetic) data (`report_agent/seed.py`).

## Example run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # вписать anthropic_api_key

docker compose up -d
python -m report_agent.seed
python -m report_agent.cli "продажи за 2024 год: динамика, структура и драйверы"
```

The output shows the plan, the attempts with their groundedness, and the final report.


## Measurements

```bash
python -m benchmark.run
```

Runs the agent over the topics from `benchmark/topics.yaml` and computes:

- **groundedness** — the part of report numbers confirmed by the data (the main metric against hallucinations);
- the part of reports that are fully grounded;
- coverage of the needed sections (summary, metrics, observations, recommendations);
- average latency and number of attempts.

The report is written to `benchmark/report.md`. Example report:

- model: `claude-opus-4-8`
- topics: 6
- avg groundedness: **0.98**
- fully grounded reports: 4/6
- avg section coverage: 1.00
- avg latency: 9.4s
- avg attempts: 1.33

| # | groundedness | coverage | attempts | latency | topic |
|---|--------------|----------|----------|---------|-------|
| 1 | 1.00 | 1.00 | 1 | 8.1s | sales for 2024: dynamics, structure, and drivers |
| 2 | 1.00 | 1.00 | 1 | 7.4s | revenue analysis by product categories and brands |
| 3 | 0.96 | 1.00 | 2 | 11.2s | customer segments: revenue contribution and average check |
| 4 | 1.00 | 1.00 | 1 | 7.9s | sales geography by store regions and countries |
| 5 | 1.00 | 1.00 | 1 | 7.0s | comparison of 2024 quarters |
| 6 | 0.94 | 1.00 | 2 | 14.8s | top customers and revenue concentration |
```

## Security

Two layers:
1. **read-only sql** — the analyst allows only a single select with no write keywords, and runs it in a postgres `read only` session with a timeout;
2. **anti-hallucination** — the factchecker checks every number in the report against the collected facts; a report with made-up numbers is not returned, but sent back to the writer for a rewrite.

## Tracing

Every graph step and llm call is wrapped in langfuse (`@observe`, `report_agent/tracing.py`):
- with the keys `langfuse_public_key` / `langfuse_secret_key` the run is shown as a tree: a `report` trace - one span per graph node (`plan`, `analyze`, `write`, `factcheck`) - a generation with model, tokens, and latency;
- without keys, tracing does nothing (a no-op) and changes nothing.

## Configuration

| variable | default |
|----------|--------------|
| `anthropic_api_key` | — |
| `database_url` | `postgresql://dwh:dwh@localhost:5432/dwh` |
| `report_agent_model` | `claude-opus-4-8` |
| `langfuse_public_key` / `langfuse_secret_key` | not set |
| `langfuse_base_url` | `https://cloud.langfuse.com` |

## Notes

Numbers are compared after rounding to hundredths. Years (2000–2099) and small whole numbers (0–12: months, quarters, top-N) are seen as okay even if they are not tied to the facts. This way the agent is not punished for "2024" or "top-5". For a stricter check you can make this list smaller. You can also add all computed values (shares, growth rates) that the user is allowed to use to the facts.
