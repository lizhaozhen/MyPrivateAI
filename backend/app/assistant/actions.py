"""Pending assistant actions: a proposed change is stored first and runs only when its owner confirms it.

The confirmed action runs with the stored arguments, exactly as shown on the card, never with a new
model reply. Status moves pending -> running -> confirmed, or pending -> cancelled.
"""

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel

from app.core.database import database, for_update
from app.core.errors import ConflictError, NotFoundError
from app.customers.sessions import CustomerSession, customer_for_upload

ACTION_LIFETIME = timedelta(hours=1)
Status = Literal["pending", "running", "confirmed", "cancelled"]


class ActionView(BaseModel):
    id: str
    tool: str
    status: Status
    arguments: dict[str, Any]
    result: dict[str, Any] | None = None


def _view(row) -> ActionView:
    return ActionView(id=row["id"], tool=row["tool"], status=row["status"], arguments=json.loads(row["arguments"]),
                      result=json.loads(row["result"]) if row["result"] else None)


def propose(session: CustomerSession, tool: str, arguments: dict[str, Any]) -> ActionView:
    """Store a proposed change; a guest gets a customer here, as with any first write."""
    values = {"id": uuid4().hex, "tool": tool, "arguments": json.dumps(arguments), "status": "pending",
              "result": None, "created_at": datetime.now(timezone.utc).isoformat()}
    with database(write=True) as connection:
        values["owner"] = customer_for_upload(connection, session)
        connection.execute("""
            INSERT INTO assistant_actions (id, customer_id, tool, arguments, status, result, created_at)
            VALUES (:id, :owner, :tool, :arguments, :status, :result, :created_at)""", values)
    return _view(values)


def claim(customer_id: str, action_id: str) -> ActionView:
    """Mark a pending action as running so a double click cannot run it twice."""
    with database(write=True) as connection:
        row = _locked(connection, customer_id, action_id)
        if row["status"] != "pending":
            raise ConflictError(f"This action is already {row['status']}.")
        if datetime.fromisoformat(row["created_at"]) < datetime.now(timezone.utc) - ACTION_LIFETIME:
            raise ConflictError("This action has expired. Ask the assistant again.")
        connection.execute("UPDATE assistant_actions SET status = 'running' WHERE id = :id", {"id": action_id})
    return _view({**dict(row), "status": "running"})


def finish(action: ActionView, result: dict[str, Any] | None) -> ActionView:
    status = "confirmed" if result is not None else "pending"
    with database(write=True) as connection:
        connection.execute("UPDATE assistant_actions SET status = :status, result = :result WHERE id = :id",
                           {"status": status, "result": json.dumps(result) if result else None, "id": action.id})
    return action.model_copy(update={"status": status, "result": result})


def cancel(customer_id: str, action_id: str) -> ActionView:
    with database(write=True) as connection:
        row = _locked(connection, customer_id, action_id)
        if row["status"] != "pending":
            raise ConflictError(f"This action is already {row['status']}.")
        connection.execute("UPDATE assistant_actions SET status = 'cancelled' WHERE id = :id", {"id": action_id})
    return _view({**dict(row), "status": "cancelled"})


def _locked(connection, customer_id: str, action_id: str):
    query = for_update(connection, "SELECT * FROM assistant_actions WHERE id = :id AND customer_id = :owner")
    row = connection.execute(query, {"id": action_id, "owner": customer_id}).fetchone()
    if row is None:
        raise NotFoundError("Action not found.")
    return row
