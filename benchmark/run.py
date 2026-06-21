import pathlib
import sys
import time

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from report_agent import llm, orchestrator

TOPICS = pathlib.Path(__file__).resolve().parent / "topics.yaml"
REPORT = pathlib.Path(__file__).resolve().parent / "report.md"

SECTIONS = ["## Резюме", "## Ключевые метрики", "## Наблюдения", "## Рекомендации"]


def coverage(report):
    return sum(s in report for s in SECTIONS) / len(SECTIONS)


def evaluate():
    topics = yaml.safe_load(TOPICS.read_text())
    results = []

    for i, topic in enumerate(topics, 1):
        started = time.perf_counter()
        res = orchestrator.report(topic)
        latency = time.perf_counter() - started

        cov = coverage(res["report"])
        results.append({
            "id": i,
            "topic": topic,
            "groundedness": res["groundedness"],
            "coverage": cov,
            "attempts": res["attempts"],
            "ok": res["ok"],
            "latency": latency,
        })
        print(f"[{i:02d}] grounded={res['groundedness']:.2f} cover={cov:.2f} "
              f"{res['attempts']} att  {latency:5.1f}s  {topic}")

    return results


def report(results):
    total = len(results)
    avg_grounded = sum(r["groundedness"] for r in results) / total
    full_grounded = sum(r["ok"] for r in results)
    avg_cover = sum(r["coverage"] for r in results) / total
    avg_latency = sum(r["latency"] for r in results) / total
    avg_attempts = sum(r["attempts"] for r in results) / total

    lines = [
        "# Benchmark report",
        "",
        f"- model: `{llm.MODEL}`",
        f"- topics: {total}",
        f"- avg groundedness: **{avg_grounded:.2f}**",
        f"- fully grounded reports: {full_grounded}/{total}",
        f"- avg section coverage: {avg_cover:.2f}",
        f"- avg latency: {avg_latency:.1f}s",
        f"- avg attempts: {avg_attempts:.2f}",
        "",
        "| # | groundedness | coverage | attempts | latency | topic |",
        "|---|--------------|----------|----------|---------|-------|",
    ]
    for r in results:
        lines.append(
            f"| {r['id']} | {r['groundedness']:.2f} | {r['coverage']:.2f} | "
            f"{r['attempts']} | {r['latency']:.1f}s | {r['topic']} |"
        )

    REPORT.write_text("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines[:9]))
    print(f"\nreport written to {REPORT}")


if __name__ == "__main__":
    report(evaluate())
