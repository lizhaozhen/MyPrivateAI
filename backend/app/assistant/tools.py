"""What an assistant tool is, and the per-request context tools run in.

A tool is a typed function the model may call. Read tools answer from the user's data straight away.
Write tools never change data themselves: they propose an action that runs after the user confirms it.
To add a capability, write a Tool and list it in ``registry.TOOLS``.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel

from app.assistant.actions import ActionView
from app.customers.sessions import CustomerSession
from app.providers.tool_chat import ToolSpec


@dataclass
class AssistantContext:
    """One request's caller and what tools collected for the reply. The model never chooses the customer."""

    session: CustomerSession
    today: date
    categories: dict[str, str]
    citations: list[dict[str, Any]] = field(default_factory=list)
    actions: list[ActionView] = field(default_factory=list)

    @property
    def customer_id(self) -> str | None:
        return self.session.customer_id


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    arguments: type[BaseModel]
    kind: Literal["read", "write"]
    run: Callable[[AssistantContext, Any], str]
    """Return text for the model. A write tool calls ``actions.propose`` instead of changing data."""
    execute: Callable[[CustomerSession, dict[str, Any]], dict[str, Any]] | None = None
    """Write tools only: apply a confirmed action's stored arguments and return the saved record."""

    def spec(self, categories: dict[str, str]) -> ToolSpec:
        schema = self.arguments.model_json_schema()
        schema.pop("title", None)
        category = schema.get("properties", {}).get("category")
        if category is not None:
            category["enum"] = list(categories)
            names = ", ".join(f"{key} ({name})" for key, name in categories.items())
            category["description"] = f"{category.get('description', '')} Choose from: {names}.".strip()
        return ToolSpec(self.name, self.description, schema)


class NoArguments(BaseModel):
    """For tools that take no input."""
