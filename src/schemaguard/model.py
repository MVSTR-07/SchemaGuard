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
class ForeignKeyViolation:
    table: str
    rowid: int | None
    referenced_table: str
    foreign_key_id: int


@dataclass(frozen=True)
class IntegrityResult:
    integrity_check: tuple[str, ...]
    foreign_key_violations: tuple[ForeignKeyViolation, ...]

    @property
    def passed(self) -> bool:
        return self.integrity_check == ("ok",) and not self.foreign_key_violations


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    table: str
    message: str


@dataclass(frozen=True)
class InspectionResult:
    database: str
    tables: tuple[Table, ...] = field(default_factory=tuple)
    views: tuple[View, ...] = field(default_factory=tuple)
    integrity: IntegrityResult = field(
        default_factory=lambda: IntegrityResult(("ok",), tuple())
    )
    findings: tuple[Finding, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

