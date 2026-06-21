import json

from .. import llm

SYSTEM = (
    "You are an analytics lead planning a report about a star-schema sales warehouse. "
    "Given a topic and the schema, produce 4-6 metrics that together cover the topic. "
    "For each metric give a short Russian title and a single read-only PostgreSQL SELECT "
    "that computes it. Use only the given tables and columns; prefer explicit JOINs. "
    'Reply with JSON only: {"items": [{"title": "...", "sql": "..."}]}.'
)


def plan(topic, ddl):
    raw = llm.complete(SYSTEM, f"Schema:\n{ddl}\n\nTopic: {topic}", max_tokens=1200)
    return _parse(raw)


def _parse(raw):
    try:
        start, end = raw.index("{"), raw.rindex("}") + 1
        items = json.loads(raw[start:end]).get("items", [])
    except (ValueError, json.JSONDecodeError):
        return []

    out = []
    for it in items:
        sql = (it.get("sql") or "").strip().rstrip(";").strip()
        if sql:
            out.append({"title": (it.get("title") or "metric").strip(), "sql": sql})
    return out
