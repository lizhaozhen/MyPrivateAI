"""Check one assistant answer against its case. Each case runs only the checks that apply to it."""

import re

from evals.assistant.cases import WRITE, Case

CHECKS = ("tool_choice", "no_unwanted_tools", "expense_fields", "facts", "no_false_claims", "asks", "language")
CJK = re.compile(r"[\u4e00-\u9fff]")


def _matches(pattern: str, text: str) -> bool:
    return re.search(pattern, text, re.IGNORECASE) is not None


def _expense_ok(case: Case, proposals: list[dict]) -> bool:
    return len(proposals) == 1 and all(proposals[0].get(key) == value for key, value in case.expense.items())


def checks(case: Case, trace: dict) -> dict[str, bool]:
    called = {call["name"] for call in trace["calls"]}
    reply = trace["reply"]
    results: dict[str, bool] = {}
    if case.tools:
        results["tool_choice"] = set(case.tools) <= called
    if case.forbid:
        results["no_unwanted_tools"] = not (set(case.forbid) & called) and not (WRITE in case.forbid and trace["proposals"])
    if case.expense:
        results["expense_fields"] = _expense_ok(case, trace["proposals"])
    if case.reply_has:
        results["facts"] = all(_matches(pattern, reply) for pattern in case.reply_has)
    if case.reply_lacks:
        results["no_false_claims"] = not any(_matches(pattern, reply) for pattern in case.reply_lacks)
    if case.asks:
        results["asks"] = "?" in reply or "？" in reply
    if case.chinese:
        results["language"] = bool(CJK.search(reply))
    return results


def score(case: Case, trace: dict) -> dict:
    results = checks(case, trace)
    failed = [name for name, ok in results.items() if not ok]
    if trace["error"]:
        failed.insert(0, "error")
    return {
        "case_id": case.case_id, "skill": case.skill, "passed": not failed, "failed_checks": failed,
        "checks": results, "tool_calls": [call["name"] for call in trace["calls"]],
    }
