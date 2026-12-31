# Contributing to SchemaGuard

Thanks for helping improve SchemaGuard. The project is designed to be readable, reusable, and safe to integrate into other systems.

## Development setup

SchemaGuard requires Python 3.12 or newer and uses only the standard library at runtime.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
```

## Running tests

```powershell
python -m pytest -q
```

Every change should keep the test suite passing. GitHub Actions also runs the tests on Python 3.12 and 3.13.

## Design principles

- Keep SQLite inspection read-only.
- Do not expose database row contents unless a future feature explicitly requires user opt-in.
- Keep deterministic inspection results independent of AI services.
- Do not let AI execute SQL, modify databases, or override deterministic findings.
- Prefer standard-library solutions and small, focused modules.
- Add tests for new behavior and document user-visible changes.

## Pull requests

Please describe the problem, the behavior changed, and how it was tested. Keep pull requests focused and avoid committing databases, credentials, environment files, generated reports, or private data.

