"""SQLite storage for statements and their ordered transaction rows."""

import json
import sqlite3

from app.billing.schemas import AnalysisDraft, SavedStatement


def ensure_tables(connection: sqlite3.Connection) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS credit_card_statements (
            document_id TEXT PRIMARY KEY NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            kind TEXT NOT NULL,
            issuer TEXT,
            currency TEXT,
            period_start TEXT,
            period_end TEXT,
            due_date TEXT,
            amount_due_cents INTEGER,
            minimum_payment_cents INTEGER,
            opening_balance_cents INTEGER,
            closing_balance_cents INTEGER,
            summary_pages TEXT NOT NULL,
            balance_difference_cents INTEGER
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS credit_card_transactions (
            document_id TEXT NOT NULL REFERENCES credit_card_statements(document_id) ON DELETE CASCADE,
            row_index INTEGER NOT NULL,
            date TEXT,
            description TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            kind TEXT NOT NULL,
            category TEXT,
            excerpt TEXT NOT NULL,
            page_number INTEGER NOT NULL,
            source_matched INTEGER NOT NULL,
            category_overridden INTEGER NOT NULL,
            category_override_revision INTEGER NOT NULL,
            PRIMARY KEY (document_id, row_index)
        )
    """)


def read_statement(connection: sqlite3.Connection, document_id: str) -> SavedStatement | None:
    record = connection.execute(
        """SELECT s.*, d.filename FROM credit_card_statements s
           JOIN documents d ON d.id = s.document_id WHERE s.document_id = ?""",
        (document_id,),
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
           FROM credit_card_transactions WHERE document_id = ? ORDER BY row_index""",
        (document_id,),
    )
    analysis = AnalysisDraft(
        summary=summary, summary_pages=pages, balance_difference_cents=difference,
        transactions=[dict(row) for row in rows],
    )
    return SavedStatement(document_id=document_id, filename=filename, analysis=analysis)


def write_statement(connection: sqlite3.Connection, statement: SavedStatement) -> None:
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
    connection.execute("DELETE FROM credit_card_transactions WHERE document_id = ?", (document_id,))
    connection.executemany(
        """INSERT INTO credit_card_transactions (
               document_id, row_index, date, description, amount_cents, kind, category, excerpt,
               page_number, source_matched, category_overridden, category_override_revision
           ) VALUES (
               :document_id, :row_index, :date, :description, :amount_cents, :kind, :category, :excerpt,
               :page_number, :source_matched, :category_overridden, :category_override_revision
           )""",
        (
            {**row.model_dump(mode="json"), "document_id": document_id, "row_index": index}
            for index, row in enumerate(analysis.transactions)
        ),
    )
