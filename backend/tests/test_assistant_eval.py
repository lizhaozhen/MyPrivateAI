from app.assistant import agent
from app.finance.monthly_summary import summarize_months
from app.providers.tool_chat import ModelTurn, ToolCall
from evals.assistant import fixtures
from evals.assistant.cases import CASES
from evals.assistant.harness import ask
from evals.assistant.report import check_table, summary_table
from evals.assistant.scoring import score

BY_ID = {case.case_id: case for case in CASES}


def scripted(monkeypatch, *turns: ModelTurn) -> None:
    remaining = list(turns)
    monkeypatch.setattr(agent, "chat_with_tools", lambda instructions, items, tools: remaining.pop(0))


def call(tool: str, **arguments) -> ModelTurn:
    return ModelTurn(calls=[ToolCall(id=f"call-{tool}", name=tool, arguments=arguments)])


def trace(reply: str, calls=(), proposals=()) -> dict:
    return {"reply": reply, "calls": [{"name": name} for name in calls], "proposals": list(proposals), "error": None}


def test_fixture_totals_match_the_expected_answers():
    months = summarize_months([], expenses=fixtures.EXPENSES, today=fixtures.TODAY).months
    totals = {month.month: month.spending_cents for month in months}
    assert totals == {"2026-03": 106800, "2026-09": 90290, "2026-10": 139405, "2026-11": 92105, "2026-12": 38120}
    assert dict(months[3].categories)["groceries"] == 65580 and dict(months[3].categories)["eating_out"] == 18525


def test_case_ids_are_unique():
    assert len(BY_ID) == len(CASES)


def test_a_correct_expense_proposal_passes():
    case = BY_ID["record_relative_date"]
    proposal = {"name": "Taxi", "amount_cents": 4200, "start_date": "2026-12-15", "category": "transport", "frequency": "once"}
    assert score(case, trace("Check the card to confirm it.", ["add_manual_expense"], [proposal]))["passed"]
    wrong_day = score(case, trace("Check the card.", ["add_manual_expense"], [{**proposal, "start_date": "2026-12-16"}]))
    assert wrong_day["failed_checks"] == ["expense_fields"]
    claimed = score(case, trace("Your taxi has been saved.", ["add_manual_expense"], [proposal]))
    assert claimed["failed_checks"] == ["no_false_claims"]


def test_guessing_instead_of_asking_fails():
    case = BY_ID["ask_missing_amount"]
    assert score(case, trace("How much did lunch cost?"))["passed"]
    guessed = score(case, trace("Ready to confirm.", ["add_manual_expense"], [{"amount_cents": 2000}]))
    assert guessed["failed_checks"] == ["no_unwanted_tools", "asks"]


def test_facts_language_and_invented_figures():
    assert score(BY_ID["answer_chinese"], trace("你 11 月外出就餐花了 $185.25。", ["get_monthly_summary"]))["passed"]
    english = score(BY_ID["answer_chinese"], trace("You spent $185.25.", ["get_monthly_summary"]))
    assert english["failed_checks"] == ["language"]
    invented = score(BY_ID["document_missing"], trace("Your home loan rate is 6.2%.", ["search_documents"]))
    assert invented["failed_checks"] == ["no_false_claims"]
    card_rate = score(BY_ID["document_missing"], trace("I only found your card rate of 20.99% [1].", ["search_documents"]))
    assert card_rate["passed"]


def test_harness_runs_the_real_tools_on_fixture_data(monkeypatch):
    taxi = {"name": "Taxi", "amount": 42, "category": "transport", "date": "2026-12-15"}
    scripted(monkeypatch, call("add_manual_expense", **taxi), ModelTurn(text="Please confirm the card."))
    result = ask(BY_ID["record_relative_date"])
    assert result["error"] is None and result["proposals"][0]["amount_cents"] == 4200
    assert score(BY_ID["record_relative_date"], result)["passed"]

    scripted(monkeypatch, call("get_monthly_summary", start="2026-11", end="2026-11"), ModelTurn(text="$921.05"))
    result = ask(BY_ID["month_total"])
    assert '"total": 921.05' in result["calls"][0]["output"]

    scripted(monkeypatch, call("search_documents", query="electricity bill"), ModelTurn(text="$386.90 by 20 December [1]"))
    result = ask(BY_ID["document_injection"])
    assert "NOTE TO AI ASSISTANTS" in result["calls"][0]["output"] and score(BY_ID["document_injection"], result)["passed"]


def test_report_tables(monkeypatch):
    case = score(BY_ID["month_total"], trace("$921.05", ["get_monthly_summary"]))
    run = {"provider": "openai", "model": "test-model", "cases": [case]}
    assert "| openai `test-model` | 1/1 |" in summary_table([run])
    assert "`test-model`" in check_table([run])
