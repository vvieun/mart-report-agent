from .. import facts

ALLOWED = set(range(0, 13)) | set(range(2000, 2100))


def _allowed(n):
    return n.is_integer() and int(n) in ALLOWED


def check(report, fact_numbers):
    used = facts.extract(report)
    grounded = {n for n in used if n in fact_numbers or _allowed(n)}
    ungrounded = sorted(used - grounded)
    score = 1.0 if not used else len(grounded) / len(used)
    return {
        "ok": not ungrounded,
        "ungrounded": ungrounded,
        "groundedness": round(score, 3),
        "used": len(used),
    }
