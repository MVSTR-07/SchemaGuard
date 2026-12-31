import json
import sqlite3
from contextlib import closing

import pytest

from schemaguard.cli import main
from schemaguard import DatabaseInspector as PublicDatabaseInspector, InspectionResult
from schemaguard.inspector import DatabaseInspector, InspectionError


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "sample.sqlite"
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.executescript(
                """
                PRAGMA foreign_keys = ON;
                CREATE TABLE authors (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
                CREATE TABLE books (
                    author_id INTEGER NOT NULL,
                    edition INTEGER NOT NULL DEFAULT 1,
                    title TEXT,
                    PRIMARY KEY (author_id, edition),
                    FOREIGN KEY (author_id) REFERENCES authors(id) ON DELETE CASCADE
                );
                CREATE INDEX books_title_idx ON books(title);
                CREATE VIEW book_titles AS SELECT title FROM books;
                """
            )
    return path


def test_discovers_schema_metadata(database):
    result = DatabaseInspector(database).inspect()
    assert [table.name for table in result.tables] == ["authors", "books"]
    assert [view.name for view in result.views] == ["book_titles"]

    books = result.tables[1]
    assert [(column.name, column.primary_key_position) for column in books.columns] == [
        ("author_id", 1), ("edition", 2), ("title", 0)
    ]
    assert books.foreign_keys[0].referenced_table == "authors"
    assert books.foreign_keys[0].on_delete == "CASCADE"
    assert any(index.name == "books_title_idx" and index.columns == ("title",) for index in books.indexes)
    assert result.integrity.passed is True
    assert result.integrity.integrity_check == ("ok",)
    assert result.integrity.foreign_key_violations == ()


def test_public_package_exports_reusable_inspection_types():
    assert PublicDatabaseInspector is DatabaseInspector
    assert InspectionResult.__name__ == "InspectionResult"


def test_can_run_integrity_checks_without_schema_discovery(database):
    result = DatabaseInspector(database).inspect_integrity()
    assert result.passed is True
    assert result.integrity_check == ("ok",)


def test_reports_foreign_key_violations_without_modifying_database(tmp_path):
    path = tmp_path / "invalid.sqlite"
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.executescript(
                """
                PRAGMA foreign_keys = OFF;
                CREATE TABLE parent (id INTEGER PRIMARY KEY);
                CREATE TABLE child (parent_id INTEGER REFERENCES parent(id));
                INSERT INTO child VALUES (999);
                """
            )

    result = DatabaseInspector(path).inspect()
    assert result.integrity.passed is False
    assert result.integrity.integrity_check == ("ok",)
    assert result.integrity.foreign_key_violations[0].table == "child"
    assert result.integrity.foreign_key_violations[0].referenced_table == "parent"

    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM child").fetchone()[0] == 1


def test_missing_database_is_rejected_without_creating_file(tmp_path):
    path = tmp_path / "missing.sqlite"
    with pytest.raises(InspectionError):
        DatabaseInspector(path).inspect()
    assert not path.exists()


def test_cli_outputs_structured_json(database, capsys):
    assert main([str(database)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["tables"][0]["name"] == "authors"
    assert payload["views"][0]["name"] == "book_titles"
    assert payload["integrity"]["integrity_check"] == ["ok"]
    assert payload["integrity"]["foreign_key_violations"] == []


def test_cli_reports_integrity_failure(database, capsys):
    with closing(sqlite3.connect(database)) as connection:
        with connection:
            connection.execute("PRAGMA foreign_keys = OFF")
            connection.execute("INSERT INTO books(author_id, edition, title) VALUES (999, 1, 'orphan')")

    assert main([str(database)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["integrity"]["foreign_key_violations"][0]["table"] == "books"
    assert payload["integrity"]["foreign_key_violations"][0]["referenced_table"] == "authors"


def test_cli_integrity_only_outputs_a_focused_result(database, capsys):
    assert main([str(database), "--integrity-only"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["database"] == str(database)
    assert payload["integrity"]["integrity_check"] == ["ok"]
    assert "tables" not in payload
    assert "views" not in payload


def test_cli_summary_outputs_readable_overview(database, capsys):
    assert main([str(database), "--summary"]) == 0
    output = capsys.readouterr().out
    assert "SchemaGuard inspection" in output
    assert "Tables: 2" in output
    assert "Views: 1" in output
    assert "Integrity: PASS" in output
    assert "Findings: 0" in output


def test_cli_version(capsys):
    with pytest.raises(SystemExit) as error:
        main(["--version"])
    assert error.value.code == 0
    assert capsys.readouterr().out.strip() == "SchemaGuard 0.1.0"


def test_cli_invalid_database_path(capsys, tmp_path):
    missing = tmp_path / "missing.sqlite"
    with pytest.raises(SystemExit) as error:
        main([str(missing)])
    assert error.value.code == 2
    assert "SQLite database does not exist" in capsys.readouterr().err


def test_reports_deterministic_finding_for_table_without_primary_key(tmp_path):
    path = tmp_path / "audit.sqlite"
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.execute("CREATE TABLE notes (body TEXT NOT NULL)")

    result = DatabaseInspector(path).inspect()
    assert result.findings[0].code == "TABLE_WITHOUT_PRIMARY_KEY"
    assert result.findings[0].severity == "warning"
    assert result.findings[0].table == "notes"


def test_handles_quoted_identifiers_and_without_rowid_tables(tmp_path):
    path = tmp_path / "edge-cases.sqlite"
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.execute(
                '''CREATE TABLE "odd'name" ("part one" TEXT, "part two" INTEGER,
                   PRIMARY KEY ("part one", "part two")) WITHOUT ROWID'''
            )

    result = DatabaseInspector(path).inspect()
    assert result.tables[0].name == "odd'name"
    assert [column.name for column in result.tables[0].columns] == ["part one", "part two"]
    assert [column.primary_key_position for column in result.tables[0].columns] == [1, 2]
    assert result.findings == ()


def test_rejects_malformed_sqlite_file(tmp_path):
    path = tmp_path / "not-sqlite.sqlite"
    path.write_bytes(b"not a SQLite database")

    with pytest.raises(InspectionError, match="Unable to inspect SQLite database"):
        DatabaseInspector(path).inspect()


def test_inspection_releases_read_only_connection(tmp_path):
    path = tmp_path / "released.sqlite"
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.execute("CREATE TABLE item (id INTEGER PRIMARY KEY)")

    inspector = DatabaseInspector(path)
    inspector.inspect()
    inspector.inspect_integrity()
    path.unlink()
    assert not path.exists()

