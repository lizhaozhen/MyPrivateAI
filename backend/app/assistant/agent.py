"""The assistant's loop: ask the model, run the tools it calls, and repeat until it replies in text."""

import logging
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.assistant.actions import ActionView
from app.assistant.registry import BY_NAME, TOOLS
from app.assistant.tools import AssistantContext
from app.billing.category_settings import CategorySettings, read_settings
from app.core.errors import AppError
from app.customers.sessions import CustomerSession
from app.documents.retrieval_schemas import Citation
from app.providers.tool_chat import ToolCall, chat_with_tools

MAX_STEPS = 6
logger = logging.getLogger("myprivateai.assistant")


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: Annotated[str, Field(min_length=1, max_length=4000)]


class AssistantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: Annotated[list[ChatMessage], Field(min_length=1, max_length=30)]

    @field_validator("messages")
    @classmethod
    def _ends_with_user(cls, messages: list[ChatMessage]) -> list[ChatMessage]:
        if messages[-1].role != "user":
            raise ValueError("The last message must come from the user.")
        return messages


class AssistantReply(BaseModel):
    reply: str
    citations: list[Citation] = []
    actions: list[ActionView] = []


def instructions(context: AssistantContext) -> str:
    return (
        "You are the assistant in MyPrivateAI, a private app for the user's documents and spending. "
        f"Today is {context.today:%A %d %B %Y} ({context.today.isoformat()}). Amounts are in AUD. "
        "Use the tools for any fact about the user's data and never invent figures. "
        "Reply in the user's language, briefly. Work out relative dates such as yesterday from today's date. "
        "To record spending, call add_manual_expense; this only proposes it, so say it is ready to confirm, "
        "not that it is saved. If the amount or the date is missing, ask a short question instead of guessing. "
        "When you use search_documents, cite passages with their bracket numbers."
    )


def respond(session: CustomerSession, request: AssistantRequest, today: date | None = None) -> AssistantReply:
    customer = session.customer_id
    categories = read_settings(customer).categories if customer else CategorySettings().categories
    context = AssistantContext(session=session, today=today or date.today(), categories=categories)
    items: list[dict[str, Any]] = [message.model_dump() for message in request.messages]
    specs = [tool.spec(categories) for tool in TOOLS]
    for _ in range(MAX_STEPS):
        turn = chat_with_tools(instructions(context), items, specs)
        if not turn.calls:
            return _reply(turn.text, context)
        for call in turn.calls:
            items.append({"type": "tool_call", "id": call.id, "name": call.name, "arguments": call.arguments})
            items.append({"type": "tool_result", "id": call.id, "name": call.name, "output": run_tool(context, call)})
    return _reply("I could not finish that request. Try asking in a simpler way.", context)


def run_tool(context: AssistantContext, call: ToolCall) -> str:
    tool = BY_NAME.get(call.name)
    if tool is None:
        return f"Unknown tool {call.name}. Use one of: {', '.join(BY_NAME)}."
    try:
        output = tool.run(context, tool.arguments.model_validate(call.arguments))
        outcome = "ok"
    except ValidationError as error:
        output, outcome = f"Invalid arguments: {_problems(error)}. Fix them or ask the user.", "invalid"
    except AppError as error:
        output, outcome = f"The tool failed: {error}", "failed"
    logger.info("assistant_tool_called", extra={"event": "assistant.tool", "tool": call.name, "outcome": outcome})
    return output


def _problems(error: ValidationError) -> str:
    return "; ".join(f"{'.'.join(map(str, item['loc'])) or 'input'}: {item['msg']}" for item in error.errors()[:5])


def _reply(text: str, context: AssistantContext) -> AssistantReply:
    return AssistantReply(reply=text, citations=context.citations, actions=context.actions)
