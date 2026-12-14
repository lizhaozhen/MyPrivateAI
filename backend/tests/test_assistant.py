from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.assistant import agent
from app.core import database as db_module
from app.documents import service
from app.main import app
from app.providers.tool_chat import ModelTurn, ToolCall

HAIRCUT = {"name": "Haircut", "amount": 35, "category": "others", "date": "2026-12-13"}


class ScriptedModel:
    """Stands in for the model: returns the scripted turns in order and records what it was sent."""

    def __init__(self, *turns: ModelTurn):
        self.turns = list(turns)
        self.seen: list[list[dict]] = []
        self.instructions = ""

    def __call__(self, instructions, items, tools):
        self.instructions = instructions
        self.tools = tools
        self.seen.append(list(items))
        return self.turns.pop(0)


def call(tool: str, **arguments) -> ModelTurn:
    return ModelTurn(calls=[ToolCall(id=f"call-{tool}", name=tool, arguments=arguments)])


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    with TestClient(app) as client:
        yield client


def chat(client, monkeypatch, *turns: ModelTurn, text: str = "I paid 35 for a haircut yesterday in cash"):
    model = ScriptedModel(*turns)
    monkeypatch.setattr(agent, "chat_with_tools", model)
    response = client.post("/api/assistant/messages", json={"messages": [{"role": "user", "content": text}]})
    return response, model


def test_an_expense_is_saved_only_after_the_user_confirms_it(client, monkeypatch):
    response, model = chat(client, monkeypatch, call("add_manual_expense", **HAIRCUT), ModelTurn(text="Ready to confirm."))
    body = response.json()
    assert response.status_code == 200 and body["reply"] == "Ready to confirm."
    [action] = body["actions"]
    assert action["status"] == "pending" and action["arguments"]["amount_cents"] == 3500
    assert "not saved yet" in model.seen[1][-1]["output"]
    assert client.get("/api/finance/expenses").json() == []

    confirmed = client.post(f"/api/assistant/actions/{action['id']}/confirm")
    assert confirmed.status_code == 200 and confirmed.json()["status"] == "confirmed"
    [saved] = client.get("/api/finance/expenses").json()
    assert saved["name"] == "Haircut" and saved["start_date"] == "2026-12-13" and saved["frequency"] == "once"
    assert client.post(f"/api/assistant/actions/{action['id']}/confirm").status_code == 409


def test_a_cancelled_action_cannot_be_confirmed(client, monkeypatch):
    response, _ = chat(client, monkeypatch, call("add_manual_expense", **HAIRCUT), ModelTurn(text="Check the card."))
    action_id = response.json()["actions"][0]["id"]
    assert client.post(f"/api/assistant/actions/{action_id}/cancel").json()["status"] == "cancelled"
    assert client.post(f"/api/assistant/actions/{action_id}/confirm").status_code == 409
    assert client.get("/api/finance/expenses").json() == []


def test_another_customer_cannot_confirm_the_action(client, monkeypatch):
    response, _ = chat(client, monkeypatch, call("add_manual_expense", **HAIRCUT), ModelTurn(text="Check the card."))
    action_id = response.json()["actions"][0]["id"]
    with TestClient(app) as other:
        other.post("/api/finance/expenses", json={
            "name": "Coffee", "amount_cents": 500, "category": "others", "frequency": "once", "start_date": "2026-12-01"})
        assert other.post(f"/api/assistant/actions/{action_id}/confirm").status_code == 404


def test_invalid_arguments_go_back_to_the_model_to_fix(client, monkeypatch):
    response, model = chat(client, monkeypatch, call("add_manual_expense", **{**HAIRCUT, "category": "pets"}),
                           call("add_manual_expense", **{**HAIRCUT, "amount": -1}), ModelTurn(text="Which category?"))
    assert response.json() == {"reply": "Which category?", "citations": [], "actions": []}
    assert "Unknown category pets" in model.seen[1][-1]["output"]
    assert "Invalid arguments: amount" in model.seen[2][-1]["output"]


def test_read_tools_answer_from_the_users_data(client, monkeypatch):
    client.post("/api/finance/expenses", json={"name": "Rates", "amount_cents": 48000, "category": "utilities",
                                               "frequency": "half_yearly", "start_date": "2026-08-31"})
    _, model = chat(client, monkeypatch, call("list_manual_expenses"), call("get_monthly_summary", start="2026-08"),
                    ModelTurn(text="You paid 480 in August."))
    assert '"monthly_equivalent": 80.0' in model.seen[1][-1]["output"]
    assert '"month": "2026-08"' in model.seen[2][-1]["output"] and '"Utilities": 480.0' in model.seen[2][-1]["output"]
    assert "Today is" in model.instructions
    category = next(tool for tool in model.tools if tool.name == "add_manual_expense").parameters["properties"]["category"]
    assert "others" in category["enum"]


def test_the_loop_stops_after_too_many_tool_calls(client, monkeypatch):
    response, _ = chat(client, monkeypatch, *[call("list_manual_expenses") for _ in range(agent.MAX_STEPS)])
    assert response.json()["reply"].startswith("I could not finish")


def test_the_conversation_must_end_with_the_user(client):
    response = client.post("/api/assistant/messages", json={"messages": [{"role": "assistant", "content": "Hi"}]})
    assert response.status_code == 422


def test_instructions_give_the_model_todays_date():
    context = agent.AssistantContext(session=None, today=date(2026, 12, 14), categories={})
    assert "Monday 14 December 2026 (2026-12-14)" in agent.instructions(context)
