"""Every tool the assistant can use, and running a confirmed action with the stored arguments."""

import logging

from app.assistant import actions
from app.assistant.document_tools import DOCUMENT_TOOLS
from app.assistant.finance_tools import FINANCE_TOOLS
from app.assistant.tools import Tool
from app.core.errors import AuthenticationRequiredError, InvalidInputError
from app.customers.sessions import CustomerSession

TOOLS: list[Tool] = [*DOCUMENT_TOOLS, *FINANCE_TOOLS]
BY_NAME = {tool.name: tool for tool in TOOLS}

logger = logging.getLogger("myprivateai.assistant")


def confirm_action(session: CustomerSession, action_id: str) -> actions.ActionView:
    if not session.customer_id:
        raise AuthenticationRequiredError("Sign in or upload a document to start a guest session.")
    action = actions.claim(session.customer_id, action_id)
    tool = BY_NAME.get(action.tool)
    if tool is None or tool.execute is None:
        actions.finish(action, None)
        raise InvalidInputError(f"No tool can run the action {action.tool}.")
    try:
        result = tool.execute(session, action.arguments)
    except Exception:
        actions.finish(action, None)
        raise
    logger.info("assistant_action_confirmed", extra={"event": "assistant.action_confirmed", "tool": action.tool})
    return actions.finish(action, result)
