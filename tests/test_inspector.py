import json
import sqlite3
from contextlib import closing

import pytest

from schemaguard.cli import main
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

