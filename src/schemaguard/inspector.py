"""Deterministic, read-only SQLite schema inspection."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

from .model import (
    Column,
    ForeignKey,
    ForeignKeyViolation,
    Finding,
    Index,
    InspectionResult,
    IntegrityResult,
    Table,
    View,
)


class InspectionError(RuntimeError):
    """Raised when a database cannot be inspected under the read-only contract."""


class DatabaseInspector:
    """Inspect SQLite schema metadata without reading user table contents."""

    def __init__(self, database: str | Path):
        self.database = Path(database)

    def inspect(self) -> InspectionResult:
        with self._readonly_connection() as connection:
            return self._inspect_connection(connection)

    def inspect_integrity(self) -> IntegrityResult:
        """Run SQLite integrity pragmas without inspecting schema or row contents."""
        with self._readonly_connection() as connection:
            return self._inspect_integrity(connection)

    @contextmanager
    def _readonly_connection(self):
        if not self.database.is_file():
            raise InspectionError(f"SQLite database does not exist: {self.database}")

        uri = f"file:{quote(str(self.database.resolve()), safe='/')}?mode=ro"
        try:
            connection = sqlite3.connect(uri, uri=True)
            connection.row_factory = sqlite3.Row
            try:
                yield connection
            finally:
                connection.close()
        except sqlite3.Error as exc:
            raise InspectionError(f"Unable to inspect SQLite database: {exc}") from exc

    def _inspect_connection(self, connection: sqlite3.Connection) -> InspectionResult:
        objects = connection.execute(
            """
            SELECT name, type, sql
            FROM sqlite_master
            WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%'
            ORDER BY type, name
            """
        ).fetchall()

        tables: list[Table] = []
        views: list[View] = []
        for obj in objects:
            if obj["type"] == "view":
                views.append(View(name=obj["name"], sql=obj["sql"]))
                continue
            tables.append(self._inspect_table(connection, obj["name"]))

        return InspectionResult(
            database=str(self.database), tables=tuple(tables), views=tuple(views),
            integrity=self._inspect_integrity(connection),
            findings=self._audit_tables(tables),
        )

    @staticmethod
    def _audit_tables(tables: list[Table]) -> tuple[Finding, ...]:
        findings: list[Finding] = []
        for table in tables:
            if not any(column.primary_key_position for column in table.columns):
                findings.append(
                    Finding(
                        code="TABLE_WITHOUT_PRIMARY_KEY",
                        severity="warning",
                        table=table.name,
                        message="Table does not declare a primary key.",
                    )
                )
        return tuple(findings)

    @staticmethod
    def _inspect_integrity(connection: sqlite3.Connection) -> IntegrityResult:
        integrity_check = tuple(
            row[0] for row in connection.execute("PRAGMA integrity_check")
        )
        foreign_key_violations = tuple(
            ForeignKeyViolation(
                table=row["table"], rowid=row["rowid"],
                referenced_table=row["parent"], foreign_key_id=row["fkid"],
            )
            for row in connection.execute("PRAGMA foreign_key_check")
        )
        return IntegrityResult(
            integrity_check=integrity_check,
            foreign_key_violations=foreign_key_violations,
        )

    def _inspect_table(self, connection: sqlite3.Connection, name: str) -> Table:
        columns = tuple(
            Column(
                name=row["name"],
                data_type=row["type"] or "",
                not_null=bool(row["notnull"]),
                default=row["dflt_value"],
                primary_key_position=row["pk"],
            )
            for row in connection.execute(
                f"PRAGMA table_xinfo({self._quote_pragma_argument(name)})"
            )
            if not row["hidden"]
        )
        foreign_keys = tuple(
            ForeignKey(
                id=row["id"], sequence=row["seq"], column=row["from"],
                referenced_table=row["table"], referenced_column=row["to"],
                on_update=row["on_update"], on_delete=row["on_delete"],
                match=row["match"],
            )
            for row in connection.execute(
                f"PRAGMA foreign_key_list({self._quote_pragma_argument(name)})"
            )
        )
        indexes = tuple(self._inspect_indexes(connection, name))
        return Table(name=name, columns=columns, foreign_keys=foreign_keys, indexes=indexes)

    def _inspect_indexes(self, connection: sqlite3.Connection, table: str) -> list[Index]:
        result: list[Index] = []
        for row in connection.execute(f"PRAGMA index_list({self._quote_pragma_argument(table)})"):
            columns = tuple(
                info["name"]
                for info in connection.execute(
                    f"PRAGMA index_info({self._quote_pragma_argument(row['name'])})"
                )
                if info["name"] is not None
            )
            result.append(
                Index(name=row["name"], unique=bool(row["unique"]), origin=row["origin"],
                      partial=bool(row["partial"]), columns=columns)
            )
        return result

    @staticmethod
    def _quote_pragma_argument(value: str) -> str:
        return "'" + value.replace("'", "''") + "'"

