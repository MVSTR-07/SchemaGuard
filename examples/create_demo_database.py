"""Create a synthetic SQLite database for SchemaGuard demonstrations."""

import argparse
import sqlite3
from pathlib import Path


SCHEMA = """
PRAGMA foreign_keys = OFF;

CREATE TABLE authors (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE books (
    author_id INTEGER NOT NULL,
    edition INTEGER NOT NULL DEFAULT 1,
    title TEXT NOT NULL,
    PRIMARY KEY (author_id, edition),
    FOREIGN KEY (author_id) REFERENCES authors(id) ON DELETE CASCADE
);

CREATE TABLE notes (
    body TEXT NOT NULL
);

CREATE INDEX books_title_idx ON books(title);

CREATE VIEW book_titles AS
SELECT title FROM books ORDER BY title;

INSERT INTO authors (id, name) VALUES
    (1, 'Ada Lovelace'),
    (2, 'Alan Turing');

INSERT INTO books (author_id, edition, title) VALUES
    (1, 1, 'Synthetic Algorithms'),
    (2, 1, 'Computing Demonstrations'),
    (999, 1, 'Orphaned Reference');

INSERT INTO notes (body) VALUES
    ('Synthetic row used to demonstrate a table without a primary key.');
"""


def create_database(output: Path) -> None:
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing database: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(output) as connection:
        connection.executescript(SCHEMA)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", nargs="?", type=Path, default=Path("examples/demo.sqlite"),
        help="destination for the synthetic database",
    )
    args = parser.parse_args()
    create_database(args.output)
    print(f"Created synthetic SchemaGuard demo database: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

