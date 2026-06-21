import re
from decimal import Decimal

_NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def _fmt(v):
    if isinstance(v, (int, float, Decimal)):
        f = float(v)
        return str(int(f)) if f.is_integer() else f"{f:.2f}"
    return str(v)


def render(facts, max_rows=12):
    blocks = []
    for f in facts:
        if "error" in f:
            blocks.append(f"## {f['title']}\n(нет данных: {f['error']})")
            continue
        head = " | ".join(f["columns"])
        body = "\n".join(" | ".join(_fmt(c) for c in r) for r in f["rows"][:max_rows])
        more = "" if len(f["rows"]) <= max_rows else f"\n… ещё {len(f['rows']) - max_rows} строк"
        blocks.append(f"## {f['title']}\n{head}\n{body}{more}")
    return "\n\n".join(blocks)


def numbers(facts):
    out = set()
    for f in facts:
        for row in f.get("rows", []):
            for c in row:
                if isinstance(c, (int, float, Decimal)):
                    out.add(round(float(c), 2))
    return out


def extract(text):
    out = set()
    for m in _NUM.findall(text):
        try:
            out.add(round(float(m.replace(",", "")), 2))
        except ValueError:
            pass
    return out
