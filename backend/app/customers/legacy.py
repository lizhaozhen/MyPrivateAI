"""Explicitly assign data imported from an installation with no customer accounts."""
import argparse

from app.core.database import database, for_update
from app.customers.schema import LEGACY_CUSTOMER


def assign_legacy_data(customer_id: str) -> int:
    with database(write=True) as connection:
        query = for_update(connection, "SELECT id FROM customers WHERE id = :id AND id != :legacy")
        values = {"id": customer_id, "legacy": LEGACY_CUSTOMER}
        if connection.execute(query, values).fetchone() is None:
            raise ValueError("Choose an existing customer ID from your target customer's session.")
        query = for_update(connection, "SELECT id FROM customers WHERE id = :legacy")
        if connection.execute(query, values).fetchone() is None:
            return 0
        legacy_settings = connection.execute(
            "SELECT 1 FROM billing_categories WHERE customer_id = :legacy", values
        ).fetchone()
        if legacy_settings and connection.execute(
            "SELECT 1 FROM billing_categories WHERE customer_id = :id", values
        ).fetchone():
            raise ValueError("The target already has custom billing settings. Resolve the settings before assigning.")
        connection.execute(
            "UPDATE billing_categories SET customer_id = :id WHERE customer_id = :legacy", values
        )
        count = connection.execute(
            "UPDATE documents SET customer_id = :id WHERE customer_id = :legacy", values
        ).rowcount
        connection.execute("DELETE FROM customers WHERE id = :legacy", values)
        return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("customer_id", help="The ID returned by /api/me for the verified target customer.")
    args = parser.parse_args()
    try:
        count = assign_legacy_data(args.customer_id)
    except ValueError as error:
        parser.error(str(error))
    print(f"Assigned {count} legacy documents and any legacy billing settings.")


if __name__ == "__main__":
    main()
