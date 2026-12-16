# Instructions for Coding Agents

This file provides guidance to coding agents when working with code in this repository.

## Critical Rules

Never ever read the `.env` file in the repository!!!

### Ownership

The commit messages shouldn't include any details on ownership at all.

Never add "Co-Authored-By: Claude..." or similar AI contributor lines to commit messages. Commit messages are not the place to make ownership statements — ownership of code is governed by company policies and agreements between employer and employee, or by the individual repository owner if no organization is involved.

## Project Overview

**Maverick** is a Python library for simulating various poker games with custom player strategies. It provides a composable, event-driven API for building and testing poker bots.

- **Package manager:** `uv`
- **Python:** >= 3.12
- **Source layout:** `src/maverick/`

## Commands

```bash
# Install dependencies (dev includes test, docs, formatting)
uv sync --group dev

# Run tests (pytest runs with -q by default via pytest.ini)
uv run pytest

# Run a single test file
uv run pytest tests/test_game.py

# Run a single test by name
uv run pytest tests/test_game.py::test_function_name

# Run tests with coverage
uv run pytest --cov-report=term-missing --cov-config=.coveragerc --cov=maverick

# Format code (Black, line length 88)
uv run black src

# Build the package
uv build
```

## Architecture

The game engine is implemented as a state machine. In terms of architecture, the following are important:

- The library should be suitable for reinforcement-learning use cases.
- When players are called for action, they should be able to fetch everything relevant, without player-sensitive information to be exposed.

## Testing

- Tests live in `tests/`, configured in `pytest.ini` and `.coveragerc`.
- Branch coverage is enabled. CI uploads results to Codecov.
- CI runs on PRs to `dev` or `main` via `.github/workflows/testing_and_coverage.yml`.
- Code quality is checked with Codacy. Use the relevant skills to check code before opening a PR.

## Documentation

Documentation for the project is written using Sphinx. The source files of the documentation can be found in the folder `docs/source` and Sphinx is configured to build the documentation into a separate build directory, which is `docs/build`. The configuration for the Sphinx project can be found in the file `docs/source/conf.py`.

The documentation has a user guide and a developer guide section, and the user facing classes, functions, enumerations, etc. are documented in the `api_reference.rst` file using the `autosummary` Sphinx extension.

### Development history

Every pull request adds an entry to the development history in `docs/source/dev_guide/history/`, in addition to updating `CHANGELOG.md`. Name the file `YYYY-MM-DD-short-slug.md` and follow the template in `docs/source/dev_guide/history/index.md`: a summary that can be read on its own first, then the details (motivation, changes, breaking changes, design decisions, performance, testing, follow-ups). Link to `design_decisions.md`, issues and PRs instead of repeating them. Entries are not edited after they are merged. These pages are excluded from `llms.txt` via `llms_txt_exclude` in `docs/source/conf.py`.

## Changelog

The changelog is mainteined in `CHANGELOG.md`. It should only cover changes made to the API. Changes made to documentation should not appear here, it would only bloat it.

## Coding Style

- You write PEP8 compliant, clean python code.
- You always use type hints.
- Use NumPy-style docstrings.
