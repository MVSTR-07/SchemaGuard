# SchemaGuard

SchemaGuard is a lightweight, privacy-first command-line utility for deterministic, read-only SQLite schema inspection.

## Project status

SchemaGuard is an active open-source MVP. The core inspection workflow is implemented and the project is now being refined incrementally for easier installation, clearer CLI usage, better desktop presentation, and straightforward reuse from Python applications.

Current focus: release validation, presentation, and final usability polish.

See [CHANGELOG.md](CHANGELOG.md) for the current release history.

## Current capabilities

SchemaGuard currently provides:

- read-only SQLite connectivity;
- discovery of user tables and views;
- column definitions, primary keys, and foreign keys;
- index metadata;
- deterministic SQLite integrity and foreign-key checks;
- deterministic schema audit findings;
- structured JSON inspection results through the CLI; and
- an integrity-only CLI mode for focused checks.

Automated tests run through GitHub Actions on Python 3.12 and 3.13.

It does not execute arbitrary SQL, expose row contents, modify databases, or require AI services. Integrity checks report SQLite's deterministic findings; they do not repair databases.

## Quick start

SchemaGuard requires Python 3.12 or newer. The runtime has no third-party dependencies.

```powershell
git clone https://github.com/MVSTR-07/SchemaGuard.git
cd SchemaGuard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

If `python` is not available on Windows, use `py -3` in the commands above.

Inspect a database:

```powershell
schemaguard path\to\database.sqlite
```

Check the installed version:

```powershell
schemaguard --version
```

Run only the integrity checks:

```powershell
schemaguard path\to\database.sqlite --integrity-only
```

For a concise human-readable overview:

```powershell
schemaguard path\to\database.sqlite --summary
```

Run the automated tests:

```powershell
python -m pytest -q
```

### Optional visual interface

If you want a visual representation of the inspection results, SchemaGuard includes an optional Tkinter desktop interface. The core CLI and inspection library remain fully usable without it.

Tkinter is included with standard Python on Windows and macOS. On some Linux distributions, install the system package `python3-tk`.

Run the GUI with:

```powershell
python -m schemaguard.gui
```

Or, after installing SchemaGuard, use:

```powershell
schemaguard-gui
```

The GUI is read-only and does not display database row contents by default.

## Python API

SchemaGuard can also be reused from another Python application:

```python
from schemaguard import DatabaseInspector

result = DatabaseInspector("path/to/database.sqlite").inspect()

for table in result.tables:
    print(table.name, [column.name for column in table.columns])

for finding in result.findings:
    print(f"{finding.severity}: {finding.message}")

if not result.integrity.passed:
    print("Integrity issues found")
```

The returned dataclasses contain deterministic metadata and findings. The inspector does not modify the database or require AI services.

## Proof-of-concept demo

Create a synthetic database containing tables, a view, keys, indexes, a deliberate foreign-key violation, and a table without a primary key:

```powershell
python examples\create_demo_database.py "$env:TEMP\schemaguard-demo.sqlite"
python -m schemaguard "$env:TEMP\schemaguard-demo.sqlite"
```

The demo contains no real or private data and is safe to use for screenshots and demonstrations.

## Development roadmap

Completed:

- Repository foundation and read-only SQLite inspection.
- Schema discovery, integrity checks, and deterministic findings.
- Structured JSON CLI output and optional Tkinter interface.
- Synthetic demonstration database and GitHub Actions testing.
- Contributor documentation and installation quick start.

Planned incremental work:

1. Improve CLI usability, help text, output clarity, and invalid-path errors.
2. Improve the existing Tkinter interface where it provides clear user benefit.
3. Expand inspection edge-case coverage without introducing speculative warnings.
4. Improve the reusable Python API and add integration examples.
5. Address measured reliability or performance issues.
6. Prepare polished documentation, screenshots, and release guidance.

AI remains optional and is not part of the core roadmap requirements. SchemaGuard will remain local-first, read-only, dependency-light, and usable without accounts or cloud services.

The package uses only the Python standard library at runtime. Install it in editable mode when using the console script:

```powershell
python -m pip install -e .
```

