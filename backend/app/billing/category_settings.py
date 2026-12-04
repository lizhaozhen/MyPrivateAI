import sqlite3
from typing import Annotated

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.billing.transaction_categories import CATEGORIES
from app.documents import service

CategoryId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
CategoryName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class CategoryRule(BaseModel):
    category: CategoryId
    revision: int


class CategorySettings(BaseModel):
    revision: int = 0
    categories: dict[CategoryId, CategoryName] = Field(
        default_factory=lambda: {key: info["label"] for key, info in CATEGORIES.items()}
    )
    rules: dict[str, CategoryRule] = Field(default_factory=dict)


class CategoryChanges(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revision: int = Field(ge=0)
    categories: dict[CategoryId, CategoryName] = Field(min_length=1, max_length=100)
    moves: dict[Description, CategoryId] = Field(default_factory=dict, max_length=5000)


def description_key(description: str) -> str:
    return " ".join(description.casefold().split())


def read_settings(connection: sqlite3.Connection | None = None) -> CategorySettings:
    if connection is None:
        with service._database() as db:
            return read_settings(db)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS billing_categories (id INTEGER PRIMARY KEY, settings TEXT NOT NULL)"
    )
    row = connection.execute("SELECT settings FROM billing_categories WHERE id = 1").fetchone()
    return CategorySettings.model_validate_json(row["settings"]) if row else CategorySettings()


def update_settings(changes: CategoryChanges) -> CategorySettings:
    names = {name.casefold() for name in changes.categories.values()}
    if "others" not in changes.categories:
        raise HTTPException(422, "Keep the Others fallback category.")
    if len(names) != len(changes.categories):
        raise HTTPException(422, "Category names must be unique.")
    moves = {description_key(source): target for source, target in changes.moves.items()}
    if any(target not in changes.categories for target in moves.values()) or len(moves) != len(changes.moves):
        raise HTTPException(422, "Each description must have one valid destination category.")
    with service._database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        current = read_settings(connection)
        if current.revision != changes.revision:
            raise HTTPException(409, "Categories changed elsewhere. Reopen the manager and try again.")
        revision = current.revision + 1
        rules = {
            key: rule if rule.category in changes.categories else CategoryRule(category="others", revision=revision)
            for key, rule in current.rules.items()
        }
        rules.update({key: CategoryRule(category=target, revision=revision) for key, target in moves.items()})
        settings = CategorySettings(revision=revision, categories=changes.categories, rules=rules)
        connection.execute("INSERT OR REPLACE INTO billing_categories VALUES (1, ?)", (settings.model_dump_json(),))
    return settings
