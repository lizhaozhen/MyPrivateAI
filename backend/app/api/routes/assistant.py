from fastapi import APIRouter

from app.assistant import actions
from app.assistant.agent import AssistantReply, AssistantRequest, respond
from app.assistant.registry import confirm_action
from app.customers.dependencies import Customer, UploadSession

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/messages", response_model=AssistantReply)
def send_message(request: AssistantRequest, session: UploadSession) -> AssistantReply:
    """Reply to the conversation so far. The client keeps the history and sends it with each message."""
    return respond(session, request)


@router.post("/actions/{action_id}/confirm", response_model=actions.ActionView)
def confirm(action_id: str, session: UploadSession) -> actions.ActionView:
    """Run a proposed action with the arguments the user saw on its card."""
    return confirm_action(session, action_id)


@router.post("/actions/{action_id}/cancel", response_model=actions.ActionView)
def cancel(action_id: str, customer: Customer) -> actions.ActionView:
    return actions.cancel(customer, action_id)
