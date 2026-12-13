from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.billing.transaction_categories import CATEGORIES
from app.core.database import DatabaseConnection, database, for_update
from app.core.errors import ConflictError, InvalidInputError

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


def read_settings(customer_id: str, connection: DatabaseConnection | None = None, *, lock: bool = False) -> CategorySettings:
    if connection is None:
        with database() as db:
            return read_settings(customer_id, db)
    query = "SELECT settings FROM billing_categories WHERE customer_id = :owner"
    if lock:
        connection.execute(
            "INSERT INTO billing_categories VALUES (:owner, :settings) ON CONFLICT (customer_id) DO NOTHING",
            {"owner": customer_id, "settings": CategorySettings().model_dump_json()},
        )
        query = for_update(connection, query)
    row = connection.execute(query, {"owner": customer_id}).fetchone()
    return CategorySettings.model_validate_json(row["settings"]) if row else CategorySettings()


def update_settings(customer_id: str, changes: CategoryChanges) -> CategorySettings:
    names = {name.casefold() for name in changes.categories.values()}
    if "others" not in changes.categories:
        raise InvalidInputError("Keep the Others fallback category.")
    if len(names) != len(changes.categories):
        raise InvalidInputError("Category names must be unique.")
    moves = {description_key(source): target for source, target in changes.moves.items()}
    if any(target not in changes.categories for target in moves.values()) or len(moves) != len(changes.moves):
        raise InvalidInputError("Each description must have one valid destination category.")
    with database(write=True) as connection:
        current = read_settings(customer_id, connection, lock=True)
        if current.revision != changes.revision:
            raise ConflictError("Categories changed elsewhere. Reopen the manager and try again.")
        revision = current.revision + 1
        rules = {
            key: rule if rule.category in changes.categories else CategoryRule(category="others", revision=revision)
            for key, rule in current.rules.items()
        }
        rules.update({key: CategoryRule(category=target, revision=revision) for key, target in moves.items()})
        settings = CategorySettings(revision=revision, categories=changes.categories, rules=rules)
        connection.execute(
            "UPDATE billing_categories SET settings = :settings WHERE customer_id = :owner",
            {"owner": customer_id, "settings": settings.model_dump_json()},
        )
    return settings
