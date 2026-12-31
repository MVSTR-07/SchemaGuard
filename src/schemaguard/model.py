"""Structured, JSON-serializable inspection models."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Column:
    name: str
    data_type: str
    not_null: bool
    default: Any
    primary_key_position: int


@dataclass(frozen=True)
class ForeignKey:
    id: int
    sequence: int
    column: str
    referenced_table: str
    referenced_column: str | None
    on_update: str
    on_delete: str
    match: str


@dataclass(frozen=True)
class Index:
    name: str
    unique: bool
    origin: str
    partial: bool
    columns: tuple[str, ...]


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[Column, ...]
    foreign_keys: tuple[ForeignKey, ...]
    indexes: tuple[Index, ...]


@dataclass(frozen=True)
class View:
    name: str
    sql: str | None


@dataclass(frozen=True)
class InspectionResult:
    database: str
    tables: tuple[Table, ...] = field(default_factory=tuple)
    views: tuple[View, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

