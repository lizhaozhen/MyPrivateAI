"""Ask the real assistant one case, with its data sources swapped for the fictional household.

The agent loop, tool definitions, argument validation and the model call are the app's own code.
Only the stores behind the tools are replaced, so nothing is read from or written to the database.
"""

from contextlib import ExitStack
from unittest.mock import patch

from app.assistant import agent, document_tools, finance_tools
from app.assistant.actions import ActionView
from app.assistant.agent import AssistantRequest, ChatMessage
from app.billing.category_settings import CategorySettings
from app.core.errors import AppError
from app.customers.sessions import CustomerSession
from evals.assistant import fixtures
from evals.assistant.cases import Case

SESSION = CustomerSession(token_hash="eval", customer_id="eval-customer", kind="guest")


def request_for(case: Case) -> AssistantRequest:
    roles = ["user", "assistant"]
    return AssistantRequest(messages=[
        ChatMessage(role=roles[index % 2], content=text) for index, text in enumerate(case.messages)
    ])


def ask(case: Case) -> dict:
    """Return the reply, every tool call with its arguments and output, and any proposed expense."""
    calls: list[dict] = []
    proposals: list[dict] = []
    real_run_tool = agent.run_tool

    def recording_run_tool(context, call):
        output = real_run_tool(context, call)
        calls.append({"name": call.name, "arguments": call.arguments, "output": output})
        return output

    def propose(session, tool, arguments):
        proposals.append(arguments)
        return ActionView(id=f"eval-action-{len(proposals)}", tool=tool, status="pending", arguments=arguments)

    replacements = [
        patch.object(agent, "run_tool", recording_run_tool),
        patch.object(agent, "read_settings", lambda customer: CategorySettings()),
        patch.object(finance_tools, "list_expenses", lambda customer: fixtures.EXPENSES),
        patch.object(finance_tools, "list_statements", lambda customer: []),
        patch.object(finance_tools.actions, "propose", propose),
        patch.object(document_tools, "search_chunks", fixtures.search_chunks),
    ]
    reply, error = "", None
    with ExitStack() as stack:
        for replacement in replacements:
            stack.enter_context(replacement)
        try:
            reply = agent.respond(SESSION, request_for(case), today=fixtures.TODAY).reply
        except AppError as failure:
            error = str(failure)
    return {"reply": reply, "calls": calls, "proposals": proposals, "error": error}
