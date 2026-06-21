import sys

from . import orchestrator


def main():
    if len(sys.argv) < 2:
        print('usage: python -m report_agent.cli "тема отчёта"')
        return

    topic = " ".join(sys.argv[1:])
    result = orchestrator.report(topic)

    print("план:", ", ".join(result["plan"]) or "(пусто)")
    for step in result["trace"]:
        v = step.get("verdict", {})
        status = "ok" if v.get("ok") else f"ungrounded {v.get('ungrounded')}"
        print(f"[попытка {step['attempt']}] groundedness={v.get('groundedness')} {status}")
    print(f"\nобоснованность: {result['groundedness']} | попыток: {result['attempts']}\n")
    print(result["report"])


if __name__ == "__main__":
    main()
