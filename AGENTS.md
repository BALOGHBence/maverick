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

### Core Components

**Game state machine** (`game.py`) — The central engine. Drives the full poker hand lifecycle: seating → blinds → betting rounds → showdown → pot distribution. Emits events through the `EventBus` after every significant action.

**Rules system** (`rules.py`) — `PokerRules` is a Pydantic model composed of:
- `DealingRules` — `max_players`, `min_players`, `hole_cards`, `board_cards_total`, `board_deal_pattern` (maps `Street` → int for custom deal sequences)
- `StakesRules` — `small_blind`, `big_blind`, `ante`
- `ShowdownRules` — `hole_cards_required` (how many of a player's own hole cards must be used; 0 for Hold'em, 2 for Omaha)

**Player system** (`player.py`, `protocol.py`) — The abstract `Player` base class uses `PlayerMeta` metaclass for auto-registration into `_registered_players`. All subclasses get a `cls_uid` class attribute for runtime lookup via `Player.get_by_uid()`. The `PlayerLike` protocol enables duck-typed player implementations without subclassing.

**Player interface** — Every player must implement:
```python
def decide(self, request: PlayerRequest) -> PlayerResponse: ...
```
`PlayerRequest` from `maverick.playerdecision` carries the player's `PlayerView`
as `request.game`, the legal actions, call/minimum wager limits and `max_amount`.
`call_amount` is capped at the stack; the deprecated `decide_action` adapter
continues to pass its original uncapped `call_amount`.
Return a `PlayerResponse` containing a `PlayerDecision`; do not construct
`PlayerAction`, which is the engine-owned record. `decide_action` remains a
deprecated compatibility path until 1.0.0. See
`docs/source/user_guide/player_migration.md` for migration details.
Optional hooks: `on_event(event: GameEvent, game: PlayerView)` for every game event, and `on_<event_type>(event, game)` (e.g. `on_hand_started`) for a specific one.

**Player views** (`playerview.py`) — Players never receive the live `Game`. `decide` receives a `PlayerRequest` whose `game` field is a `PlayerView`; player hooks receive a `PlayerView` directly. It is a frozen, per-seat copy with `state` (redacted `GameState`), `rules`, `history`, `holding`, `me` and `get_player_snapshot()`. Other players' holdings are `None` until they are revealed at showdown, `GAME_STATE_CHANGED` payloads are redacted for player hooks and left out of `PlayerView.history`, and the deck, table and strategy objects are not reachable. Action rationale and payload are visible to the acting player but redacted from other players' hooks and history. `Player.game` returns the last view a player received. External `EventBus` listeners still get the full `Game`. Never pass `Game` (or anything referencing it) to player code.

**State models** (`state.py`, `playerstate.py`) — `GameState` and `PlayerState` are immutable frozen Pydantic models. `GameState` captures the full table snapshot (street, pot, community cards, positions, all player states).

**Event system** (`events.py`, `eventbus.py`) — `GameEvent` is an immutable frozen Pydantic model with `extra="forbid"`. Register handlers via:
```python
token = game.event_bus.subscribe(
    event_type,       # GameEventType or None for all
    handler,          # callable(GameEvent, Game)
    priority=0,       # higher priority executes first
    once=False,       # auto-unsubscribe after first call
    mask=None,        # optional filter function
)
game.event_bus.unsubscribe(token)
```

**Table** (`table.py`) — Manages seating, seat assignment, and button position across hands. `Table.next_occupied_seat(start, active=False)` uses circular modulo navigation.

**Hand evaluation** (`utils/scoring.py`, `utils/holding_strength.py`) — `score_hand(cards)` evaluates a 5–7 card hand into `(HandType, float_score)`. `estimate_holding_strength(holding, community_cards, deck)` runs a Monte Carlo simulation for decision-making.

### Non-Obvious Semantics

- **`PlayerDecision.amount`** for BET/RAISE is the requested chips to add now, not a raise-to amount. **`PlayerAction.amount`** is different: it records the chips that actually moved for every action (0 for FOLD/CHECK, call chips for CALL, the stack for ALL_IN, and the wager for BET/RAISE).
- **`HandType`** is a comparable enum (`<`, `<=`, `>`, `>=` all supported).
- **Game constructor parameters** override corresponding `PokerRules` fields if provided, enabling quick configuration without building a full rules object.
- **`GameState` serialization** stores player class names for later reconstruction. Custom `field_serializer` handles this.
- Event handlers can safely subscribe/unsubscribe during event processing without affecting the current dispatch cycle.

### Data Flow

```
Game.start()
  → deal hole cards
  → post blinds
  → for each betting round:
      → call player.decide(request) for each active player
      → build PlayerAction → validate decision → update pot/state → emit event
  → deal community cards (flop/turn/river)
  → showdown: score hands → distribute pot → emit POT_WON events
  → next hand or FINISHED
```

### Enums (`enums.py`)

Key enums used throughout: `Street`, `GameStage`, `ActionType`, `GameEventType`, `HandType`, `PlayerStateType` (ACTIVE, FOLDED, ALL_IN, ELIMINATED).

### Built-in Players (`players/`)

- **Simple:** `FoldBot`, `CallBot`, `AggressiveBot`
- **Archetypes:** 15 strategy bots (TightAggressive, LoosePassive, GTO, Shark, Fish, etc.) in `players/archetypes/`

## Git Workflow

- **Branches:** `main` (stable) and `dev` (development). Feature branches cut from `dev`, PRs target `dev`. Feature branches follow the naming convention `feature/<the name of the feature branch>`
- **PRs to `main`** only come from `dev` (enforced by CI).
- **Versioning:** Semantic versioning; `CHANGELOG.md` follows Keep a Changelog format.

## Testing

- Tests live in `tests/`, configured in `pytest.ini` and `.coveragerc`.
- Branch coverage is enabled. CI uploads results to Codecov.
- CI runs on PRs to `dev` or `main` via `.github/workflows/testing_and_coverage.yml`.

## Documentation

Documentation for the project is written using Sphinx. The source files of the documentation can be found in the folder `docs/source` and Sphinx is configured to build the documentation into a separate build directory, which is `docs/build`. The configuration for the Sphinx project can be found in the file `docs/source/conf.py`.

The documentation has a user guide and a developer guide section, and the user facing classes, functions, enumerations, etc. are documented in the `api_reference.rst` file using the `autosummary` Sphinx extension.

### Development history

Every pull request adds an entry to the development history in `docs/source/dev_guide/history/`, in addition to updating `CHANGELOG.md`. Name the file `YYYY-MM-DD-short-slug.md` and follow the template in `docs/source/dev_guide/history/index.md`: a summary that can be read on its own first, then the details (motivation, changes, breaking changes, design decisions, performance, testing, follow-ups). Link to `design_decisions.md`, issues and PRs instead of repeating them. Entries are not edited after they are merged. These pages are excluded from `llms.txt` via `llms_txt_exclude` in `docs/source/conf.py`.

## Coding Style

- You write PEP8 compliant, clean python code.
- You always use type hints.
