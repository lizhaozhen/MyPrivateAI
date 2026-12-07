import pytest

from app.core.database import database
from app.customers.sessions import COOKIE_NAME, create_customer, create_session


@pytest.fixture
def new_customer():
    def create():
        with database(write=True) as connection:
            customer_id = create_customer(connection, "guest")
            return customer_id, {COOKIE_NAME: create_session(connection, customer_id)}

    return create
