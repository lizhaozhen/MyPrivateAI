"""Chat with tool calling, behind one provider-neutral interface for OpenAI and Ollama.

Conversation items use a small neutral shape so the agent loop never sees provider formats:
``{"role": "user" | "assistant", "content": str}``, ``{"type": "tool_call", "id", "name", "arguments"}``
and ``{"type": "tool_result", "id", "name", "output"}``.
"""

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List
from uuid import uuid4

from app.core.config import LLM_BASE_URL, LLM_MODEL, LLM_PROVIDER
from app.core.errors import ProviderResponseError, UnsupportedProviderError
from app.providers.ollama_api import _post as ollama_post
from app.providers.openai_api import _read_output_items
from app.providers.openai_api import _request as openai_request

TOKEN_LIMIT = 1200


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: Dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: Dict[str, Any]


@dataclass
class ModelTurn:
    text: str = ""
    calls: List[ToolCall] = field(default_factory=list)


def chat_with_tools(instructions: str, items: List[Dict[str, Any]], tools: List[ToolSpec]) -> ModelTurn:
    if LLM_PROVIDER == "openai":
        return _openai_turn(instructions, items, tools)
    if LLM_PROVIDER == "ollama":
        return _ollama_turn(instructions, items, tools)
    raise UnsupportedProviderError("Unsupported chat model provider.")


def _arguments(raw: Any) -> Dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(raw or "{}")
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _openai_turn(instructions: str, items: List[Dict[str, Any]], tools: List[ToolSpec]) -> ModelTurn:
    payload = {
        "model": LLM_MODEL, "instructions": instructions, "input": [_openai_item(item) for item in items],
        "tools": [{"type": "function", "name": tool.name, "description": tool.description,
                   "parameters": tool.parameters} for tool in tools],
        "max_output_tokens": TOKEN_LIMIT, "store": False,
    }
    result = openai_request("responses", payload, LLM_BASE_URL)
    output = result.get("output") if isinstance(result.get("output"), list) else []
    calls = [ToolCall(str(item.get("call_id") or uuid4().hex), str(item.get("name")), _arguments(item.get("arguments")))
             for item in output if isinstance(item, dict) and item.get("type") == "function_call"]
    text = result.get("output_text") or _read_output_items([item for item in output if item.get("type") == "message"])
    return _checked(ModelTurn(text=(text or "").strip(), calls=calls))


def _openai_item(item: Dict[str, Any]) -> Dict[str, Any]:
    if item.get("type") == "tool_call":
        return {"type": "function_call", "call_id": item["id"], "name": item["name"],
                "arguments": json.dumps(item["arguments"])}
    if item.get("type") == "tool_result":
        return {"type": "function_call_output", "call_id": item["id"], "output": item["output"]}
    return {"role": item["role"], "content": item["content"]}


def _ollama_turn(instructions: str, items: List[Dict[str, Any]], tools: List[ToolSpec]) -> ModelTurn:
    payload = {
        "model": LLM_MODEL, "stream": False, "think": False, "options": {"num_predict": TOKEN_LIMIT},
        "messages": [{"role": "system", "content": instructions}, *_ollama_messages(items)],
        "tools": [{"type": "function", "function": {"name": tool.name, "description": tool.description,
                                                    "parameters": tool.parameters}} for tool in tools],
    }
    message = ollama_post(LLM_BASE_URL, "chat", payload).get("message")
    if not isinstance(message, dict):
        raise ProviderResponseError("Ollama returned an invalid chat response.")
    calls = [ToolCall(uuid4().hex, str(call["function"].get("name")), _arguments(call["function"].get("arguments")))
             for call in message.get("tool_calls") or [] if isinstance(call, dict) and isinstance(call.get("function"), dict)]
    return _checked(ModelTurn(text=str(message.get("content") or "").strip(), calls=calls))


def _ollama_messages(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    messages: List[Dict[str, Any]] = []
    for item in items:
        if item.get("type") == "tool_call":
            call = {"function": {"name": item["name"], "arguments": item["arguments"]}}
            if messages and messages[-1].get("role") == "assistant" and "tool_calls" in messages[-1]:
                messages[-1]["tool_calls"].append(call)
            else:
                messages.append({"role": "assistant", "content": "", "tool_calls": [call]})
        elif item.get("type") == "tool_result":
            messages.append({"role": "tool", "tool_name": item["name"], "content": item["output"]})
        else:
            messages.append({"role": item["role"], "content": item["content"]})
    return messages


def _checked(turn: ModelTurn) -> ModelTurn:
    if not turn.text and not turn.calls:
        raise ProviderResponseError("The model returned an empty reply.")
    return turn
