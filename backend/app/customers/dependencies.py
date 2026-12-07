from typing import Annotated

from fastapi import Depends, HTTPException

from app.customers.sessions import CustomerSession, current_session, start_upload_session

OptionalSession = Annotated[CustomerSession | None, Depends(current_session)]
UploadSession = Annotated[CustomerSession, Depends(start_upload_session)]


def optional_customer(session: OptionalSession) -> str | None:
    return session.customer_id if session else None


def require_customer(session: OptionalSession) -> str:
    customer_id = optional_customer(session)
    if not customer_id:
        raise HTTPException(401, "Sign in or upload a document to start a guest session.")
    return customer_id


OptionalCustomer = Annotated[str | None, Depends(optional_customer)]
Customer = Annotated[str, Depends(require_customer)]
