"""Relational storage for statements and their ordered transaction rows."""

import json

from app.billing.schemas import AnalysisDraft, SavedStatement
from app.core.database import DatabaseConnection


def read_statement(connection: DatabaseConnection, document_id: str) -> SavedStatement | None:
    record = connection.execute(
        """SELECT s.*, d.filename FROM credit_card_statements s
           JOIN documents d ON d.id = s.document_id WHERE s.document_id = :id""",
        {"id": document_id},
    ).fetchone()
    if record is None:
        return None
    summary = dict(record)
    filename = summary.pop("filename")
    summary.pop("document_id")
    pages = json.loads(summary.pop("summary_pages"))
    difference = summary.pop("balance_difference_cents")
    rows = connection.execute(
        """SELECT date, description, amount_cents, kind, category, excerpt, page_number,
                  source_matched, category_overridden, category_override_revision
           FROM credit_card_transactions WHERE document_id = :id ORDER BY row_index""",
        {"id": document_id},
    )
    analysis = AnalysisDraft(
        summary=summary, summary_pages=pages, balance_difference_cents=difference,
        transactions=[dict(row) for row in rows],
    )
    return SavedStatement(document_id=document_id, filename=filename, analysis=analysis)


def write_statement(connection: DatabaseConnection, statement: SavedStatement) -> None:
    document_id, analysis = statement.document_id, statement.analysis
    connection.execute(
        """INSERT INTO credit_card_statements (
               document_id, kind, issuer, currency, period_start, period_end, due_date,
               amount_due_cents, minimum_payment_cents, opening_balance_cents, closing_balance_cents,
               summary_pages, balance_difference_cents
           ) VALUES (
               :document_id, :kind, :issuer, :currency, :period_start, :period_end, :due_date,
               :amount_due_cents, :minimum_payment_cents, :opening_balance_cents, :closing_balance_cents,
               :summary_pages, :balance_difference_cents
           ) ON CONFLICT(document_id) DO UPDATE SET
               kind = excluded.kind, issuer = excluded.issuer, currency = excluded.currency,
               period_start = excluded.period_start, period_end = excluded.period_end, due_date = excluded.due_date,
               amount_due_cents = excluded.amount_due_cents, minimum_payment_cents = excluded.minimum_payment_cents,
               opening_balance_cents = excluded.opening_balance_cents, closing_balance_cents = excluded.closing_balance_cents,
               summary_pages = excluded.summary_pages, balance_difference_cents = excluded.balance_difference_cents""",
        {
            **analysis.summary.model_dump(mode="json"),
            "document_id": document_id,
            "summary_pages": json.dumps(analysis.summary_pages),
            "balance_difference_cents": analysis.balance_difference_cents,
        },
    )
    _write_transactions(connection, statement)


def _write_transactions(connection: DatabaseConnection, statement: SavedStatement) -> None:
    document_id, analysis = statement.document_id, statement.analysis
    connection.execute("DELETE FROM credit_card_transactions WHERE document_id = :id", {"id": document_id})
    if not analysis.transactions:
        return
    connection.executemany(
        """INSERT INTO credit_card_transactions (
               document_id, row_index, date, description, amount_cents, kind, category, excerpt,
               page_number, source_matched, category_overridden, category_override_revision
           ) VALUES (
               :document_id, :row_index, :date, :description, :amount_cents, :kind, :category, :excerpt,
               :page_number, :source_matched, :category_overridden, :category_override_revision
           )""",
        [
            {
                **row.model_dump(mode="json"), "document_id": document_id, "row_index": index,
                "source_matched": int(row.source_matched),
                "category_overridden": int(row.category_overridden),
            }
            for index, row in enumerate(analysis.transactions)
        ],
    )
