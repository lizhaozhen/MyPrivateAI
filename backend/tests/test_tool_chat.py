import pytest

from app.core.errors import ProviderResponseError
from app.providers import tool_chat
from app.providers.tool_chat import ToolSpec, chat_with_tools

TOOLS = [ToolSpec("list_manual_expenses", "List expenses.", {"type": "object", "properties": {}})]
ITEMS = [
    {"role": "user", "content": "What do I pay regularly?"},
    {"type": "tool_call", "id": "c1", "name": "list_manual_expenses", "arguments": {}},
    {"type": "tool_result", "id": "c1", "name": "list_manual_expenses", "output": "[]"},
]


def test_openai_sends_function_items_and_reads_calls(monkeypatch):
    sent = {}

    def fake_request(path, payload, base_url):
        sent.update(payload)
        return {"output": [{"type": "function_call", "call_id": "c2", "name": "get_monthly_summary",
                            "arguments": '{"start": "2026-11"}'}]}

    monkeypatch.setattr(tool_chat, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(tool_chat, "openai_request", fake_request)
    turn = chat_with_tools("Be brief.", ITEMS, TOOLS)
    assert turn.calls[0].id == "c2" and turn.calls[0].arguments == {"start": "2026-11"}
    assert sent["instructions"] == "Be brief." and sent["store"] is False
    assert sent["input"][1] == {"type": "function_call", "call_id": "c1", "name": "list_manual_expenses", "arguments": "{}"}
    assert sent["input"][2] == {"type": "function_call_output", "call_id": "c1", "output": "[]"}
    assert sent["tools"][0]["type"] == "function" and sent["tools"][0]["name"] == "list_manual_expenses"


def test_openai_reads_a_text_reply(monkeypatch):
    monkeypatch.setattr(tool_chat, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(tool_chat, "openai_request", lambda *_: {"output": [
        {"type": "message", "content": [{"type": "output_text", "text": "Nothing regular yet."}]}]})
    assert chat_with_tools("", ITEMS, TOOLS).text == "Nothing regular yet."


def test_ollama_groups_tool_calls_and_reads_them(monkeypatch):
    sent = {}

    def fake_post(base_url, endpoint, payload):
        sent.update(payload)
        return {"message": {"role": "assistant", "content": "",
                            "tool_calls": [{"function": {"name": "list_manual_expenses", "arguments": {}}}]}}

    monkeypatch.setattr(tool_chat, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(tool_chat, "ollama_post", fake_post)
    turn = chat_with_tools("Be brief.", ITEMS, TOOLS)
    assert turn.calls[0].name == "list_manual_expenses" and turn.calls[0].id
    roles = [message["role"] for message in sent["messages"]]
    assert roles == ["system", "user", "assistant", "tool"]
    assert sent["messages"][3] == {"role": "tool", "tool_name": "list_manual_expenses", "content": "[]"}
    assert sent["tools"][0]["function"]["name"] == "list_manual_expenses"


def test_an_empty_reply_is_an_error(monkeypatch):
    monkeypatch.setattr(tool_chat, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(tool_chat, "ollama_post", lambda *_: {"message": {"content": ""}})
    with pytest.raises(ProviderResponseError):
        chat_with_tools("", ITEMS, TOOLS)
