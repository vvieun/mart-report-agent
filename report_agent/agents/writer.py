from .. import llm

SYSTEM = (
    "You are a data analyst writing a concise analytical report in Russian Markdown. "
    "Use ONLY numbers that appear in the provided facts — never invent or compute new figures. "
    "Structure with exactly these headings: "
    "'## Резюме', '## Ключевые метрики', '## Наблюдения', '## Рекомендации'. "
    "Be specific and reference the metrics. Return Markdown only, no code fences."
)


def write(topic, facts_text, feedback=None):
    parts = [f"Тема отчёта: {topic}", f"Факты (только эти числа можно использовать):\n{facts_text}"]
    if feedback:
        parts.append(
            "В прошлой версии были числа, которых нет в фактах: "
            f"{feedback}. Перепиши отчёт, используя только числа из фактов."
        )
    return llm.complete(SYSTEM, "\n\n".join(parts))
