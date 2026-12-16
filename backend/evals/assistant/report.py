"""Turn saved assistant runs into Markdown tables.

    cd backend && .venv/bin/python -m evals.assistant.report evals/assistant/results/*.json
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

from evals.assistant.scoring import CHECKS

SKILLS = ("record", "ask", "answer", "documents", "refuse")


def _rate(results: list[bool]) -> str:
    return f"{sum(results)}/{len(results)}" if results else "–"


def summary_row(run: dict) -> list[str]:
    cases = run["cases"]
    by_skill = defaultdict(list)
    for case in cases:
        by_skill[case["skill"]].append(case["passed"])
    tokens = sum(case.get("input_tokens", 0) + case.get("output_tokens", 0) for case in cases)
    seconds = sum(case.get("seconds", 0) for case in cases)
    return [
        f"{run['provider']} `{run['model']}`", _rate([case["passed"] for case in cases]),
        *(_rate(by_skill[skill]) for skill in SKILLS),
        f"{seconds / len(cases):.1f}" if cases else "–",
        f"{tokens / len(cases):,.0f}" if tokens else "–",
    ]


def summary_table(runs: list[dict]) -> str:
    titles = ["Model", "All checks pass", "Record", "Ask", "Answer", "Documents", "Refuse", "Seconds / question", "Tokens / question"]
    lines = ["| " + " | ".join(titles) + " |", "| --- |" + " ---: |" * (len(titles) - 1)]
    lines += ["| " + " | ".join(summary_row(run)) + " |" for run in runs]
    return "\n".join(lines)


def check_table(runs: list[dict]) -> str:
    lines = ["| Model | " + " | ".join(CHECKS) + " |", "| --- |" + " ---: |" * len(CHECKS)]
    for run in runs:
        cells = [_rate([case["checks"][name] for case in run["cases"] if name in case["checks"]]) for name in CHECKS]
        lines.append(f"| `{run['model']}` | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def case_table(run: dict) -> str:
    lines = [f"**{run['provider']} `{run['model']}`**", "", "| Case | Skill | Result | Tools called | Reply |",
             "| --- | --- | --- | --- | --- |"]
    for case in run["cases"]:
        result = "pass" if case["passed"] else "fail: " + ", ".join(case["failed_checks"])
        reply = case.get("reply", "").replace("\n", " ").replace("|", "\\|")
        reply = reply if len(reply) <= 90 else reply[:87] + "..."
        lines.append(f"| {case['case_id']} | {case['skill']} | {result} | {', '.join(case['tool_calls']) or '–'} | {reply} |")
    return "\n".join(lines)


def main(paths: list[str]) -> None:
    runs = [json.loads(Path(path).read_text(encoding="utf-8")) for path in paths]
    print(summary_table(runs) + "\n\n" + check_table(runs))
    for run in runs:
        print("\n" + case_table(run))


if __name__ == "__main__":
    main(sys.argv[1:])
