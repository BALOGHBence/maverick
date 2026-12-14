---
myst:
  html_meta:
    description: "High-level overview of what Maverick can do and how its main components fit together."
---

# Overview

Maverick is a Python library for simulating poker games with a small, composable API.
It’s designed for experiments: swapping player strategies, observing events, and running repeatable simulations.

## What You Can Do With Maverick

- Run a full game loop with betting rounds, dealing, and showdown.
- Plug in custom players (bots/agents) by implementing a single `decide` method.
- Observe the game through an event stream for logging, analytics, or debugging.
- Evaluate hands and estimate holding strength.

## Core Concepts

### `Game`

{class}`~maverick.game.Game` is the main engine.
It holds the state machine, applies rules, requests actions from players, registers actions, and emits events.

Key inputs:

- Stakes: small blind, big blind (and optional ante)
- Table sizing rules: min/max players
- `max_hands`: stop condition

### `Player` and `PlayerLike`

Players are asked to act when it is their turn. Built-in players live under {mod}`maverick.players`.
For your own strategy, implement the {class}`~maverick.player.Player` abstract base class (or any object that satisfies {class}`~maverick.protocol.PlayerLike`).

The required method takes one {class}`~maverick.playerdecision.PlayerRequest`
and returns a {class}`~maverick.playerdecision.PlayerResponse`:

```python
def decide(self, request: PlayerRequest) -> PlayerResponse:
    if request.can(ActionType.CHECK):
        return PlayerResponse.check()
    if request.can(ActionType.CALL):
        return PlayerResponse.call()
    return PlayerResponse.fold()
    ...
```

Where:

- `request.game` is a {class}`~maverick.playerview.PlayerView`, a read-only view
  from your seat. It holds public table state, rules, event history and your own
  hole cards, but not the deck or opponents' unrevealed cards.
- `request.valid_actions` lists the legal actions; `request.can(action_type)`
  checks whether a particular action is available.
- `request.call_amount`, `min_bet_amount` and `min_raise_amount` are the chips
  to add now to call, make a minimum bet or complete a minimum raise.
  `call_amount` is capped at `max_amount` (the remaining stack).
- `request.max_amount` is the maximum number of chips you can add now (your
  remaining stack). All these amounts are chip deltas, not total bet sizes.
- `PlayerResponse` contains a `PlayerDecision` plus optional rationale and
  JSON-compatible payload. Rationale and payload are private to the acting
  player; other players' views redact them.

The engine turns the response into a {class}`~maverick.playeraction.PlayerAction`
record. Its `amount` is the number of chips that actually moved, including zero
for FOLD and CHECK. See {doc}`user_guide/player_migration` for migrating players
from the deprecated `decide_action` API.

### `PlayerAction` and `ActionType`

The engine turns the response into a {class}`~maverick.playeraction.PlayerAction`
record with an {class}`~maverick.enums.ActionType` (e.g.
{data}`~maverick.enums.ActionType.FOLD`,
{data}`~maverick.enums.ActionType.CHECK`,
{data}`~maverick.enums.ActionType.CALL`,
{data}`~maverick.enums.ActionType.BET`,
{data}`~maverick.enums.ActionType.RAISE`,
{data}`~maverick.enums.ActionType.ALL_IN`). The recorded `amount` is the chips
that actually moved for every action. The engine validates decisions against
the current rules and state.

### Rules and State

- {class}`~maverick.rules.PokerRules` groups dealing/stakes/showdown rule sets.
- {class}`~maverick.state.GameState` and {class}`~maverick.playerstate.PlayerState` hold the runtime state.

If you’re building simulations, you typically configure rules once and then run many games.

### Events

The engine emits {class}`~maverick.events.GameEvent` instances (via an internal {class}`~maverick.eventbus.EventBus`) as the game progresses.
This is the primary integration point for:

- logging
- metrics
- hand replays
- custom tooling

See {doc}`user_guide/events` for details.

## A Minimal Flow

For a runnable end-to-end example, see {doc}`getting_started`.
At a high level:

1. Create a {class}`~maverick.game.Game`
2. Add players via {meth}`~maverick.game.Game.add_player`
3. Call {meth}`~maverick.game.Game.start`

## Where To Go Next

- {doc}`getting_started`
- {doc}`user_guide/index`
- {doc}`api_reference`
