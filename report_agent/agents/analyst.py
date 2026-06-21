import re

from .. import db

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|"
    r"merge|copy|call|do|vacuum|reindex|comment)\b",
    re.IGNORECASE,
)


def safe(sql):
    s = sql.strip().rstrip(";")
    if ";" in s:
        return False
    if not re.match(r"(?is)^\s*(with|select)\b", s):
        return False
    return FORBIDDEN.search(s) is None


def gather(plan):
    facts = []
    for item in plan:
        if not safe(item["sql"]):
            facts.append({**item, "error": "unsafe sql skipped"})
            continue
        try:
            columns, rows = db.run(item["sql"])
            facts.append({**item, "columns": columns, "rows": rows})
        except Exception as e:
            facts.append({**item, "error": str(e).strip().splitlines()[0]})
    return facts
