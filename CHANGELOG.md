# Changelog

All notable changes to this project will be documented in this file. If you are interested in bug fixes, enhancements etc., best follow the project on GitHub.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.12.0] - 2026.12.14

### Added

- Added `PlayerRequest`, `PlayerDecision` and `PlayerResponse` as the structured
  input and output models for player decisions. `PlayerRequest` contains the
  player's view, legal actions and chip limits; `PlayerResponse` can include
  private rationale and JSON-compatible payload metadata.
- Added the `Player.decide(request)` interface and convenience constructors on
  `PlayerDecision` and `PlayerResponse`.
- Added `PlayerAction.rationale` to recorded decisions.
- `PlayerDecision` gives the action type by name in JSON and in its JSON
  schema (`"RAISE"` instead of `5`), so LLMs get a readable list of actions.
  It also accepts the numeric values. Recorded actions, save games and
  replays still store the numeric values.

### Changed

- **Breaking:** `PlayerLike` now requires `decide(request)`. The engine still
  supports players that only implement `decide_action` during the deprecation
  period, but emits a `DeprecationWarning`; migrate before `decide_action` is
  removed in 1.0.0.
- **Breaking:** Rationale and payload are private to the acting player. Other
  players receive events and history with `rationale=None` and `payload={}`;
  external listeners and game records retain the full values.
- **Breaking:** `PlayerAction.amount` now records the chips actually moved for
  every action (0 for FOLD and CHECK, capped call chips for CALL, the stack for
  ALL_IN, and the wager for BET or RAISE). Older saves and replays may still
  contain `None` for this field.
- The engine now creates `PlayerAction` records, including the acting player's
  UID and decision time, from the request and response. Legacy `PlayerAction`
  returns from `decide_action` are converted during the compatibility period;
  engine-owned fields replace the values supplied by the legacy player.
- **Breaking:** `PlayerResponse.payload` must contain JSON values in both
  isolation modes. Isolated player responses remain subject to the 1 MB
  worker-message limit.
- `PlayerRequest.call_amount` is capped at the player's stack. The deprecated
  `decide_action` compatibility path continues to receive the original,
  uncapped amount.
- **Breaking:** `PlayerAction` is now frozen.

## [0.11.0] - 2026.12.11

### Fixed

- A player who is the only one left able to act is now asked to call or fold an all-in they have not matched. Before, the betting round ended without them: the board was dealt and the unmatched part of the all-in went back to the player who shoved, as a separate `POT_WON`. The usual trigger was everyone folding to a small blind who shoved, so the big blind never got to respond ([#127](https://github.com/BALOGHBence/maverick/issues/127)).

### Changed

- When every other player still in the hand is all-in, a player can no longer bet or raise, and can go all-in only if it does not put in more than the call. `BET`, `RAISE` and such an `ALL_IN` are left out of `valid_actions`, and a bot that chooses one anyway is folded, like any other invalid action. Before, the extra chips came back to the player as an uncalled bet.

## [0.10.0] - 2026.12.11

### Fixed

- The showdown no longer raises `RuntimeError: No eligible players for a pot segment.` when only folded players paid into a layer of the pot. If one folded player paid into it, the chips go back to that player. If several did, the chips go to the best hand still in the pot. The usual trigger was a big blind all-in for less than the small blind, followed by the small blind folding ([#124](https://github.com/BALOGHBence/maverick/issues/124)).

## [0.9.0] - 2026.12.11

### Added

- Added "Poker, step by step", an interactive beginner's guide to No-Limit Texas Hold'em, served with GitHub Pages from the `pages/` folder. A new workflow deploys it whenever it changes on `main`.
- Linked the interactive poker guide from the README, the main page of the documentation and the Poker Fundamentals page.
- Added `maverick.utils.get_builtin_players()`, which returns the player classes that ship with Maverick, keyed by class name. Player classes defined outside the `maverick` package are left out.
- Added the `show_hole_cards` option to `GameTranscriber`. With `GameTranscriber(game, show_hole_cards=True)`, the transcript lists every player's hole cards when they are dealt, not only the ones revealed at showdown. It is off by default, because such a transcript contains hidden information.

### Fixed

- A subclass of a player class no longer takes its parent's place in `Player.get_by_uid()`. Before, `class MyBot(CallBot)` inherited `CallBot.cls_uid` and `Player.get_by_uid(CallBot.cls_uid)` returned `MyBot`. Now a class is registered under a uid only if it sets `cls_uid` itself.
- Player classes with the same name in different modules no longer replace each other in the internal player registry.
- `GameTranscriber` now reports each player's current stack after every action. Before, it always showed the stack the player had when the transcriber started listening.
- `GameTranscriber` no longer fails on players added to the game after it started listening.
- `GameTranscriber` now logs all-in actions, with the player's total bet on the street. Before, an all-in was left out of the transcript.
- `Game.start()` now raises a `ValueError` naming the players without chips. Before, the game crashed with a `TypeError` while assigning the blinds.

## [0.8.0] - 2026.11.21

### Added

- Added saving games to disk, for replay and resume. With `Game(save_dir=...)`, the game writes the events of every hand, each with the full table state after it, and a checkpoint to resume from whenever a hand ends. Saves are versioned JSON only: loading them never unpickles data or imports code.
- Added `Game.load(save_dir, players=...)`, which loads a saved game to continue it with `Game.start()` from the end of the last completed hand, including after a crash. The players are supplied by the caller and get their state back through `import_state`. A resumed game deals the same cards as one that was never interrupted.
- Added the `Replay` class, which steps through a saved game event by event or hand by hand, without creating the game or any players.
- Added the `GAME_RESUMED` event type, emitted when a loaded game continues.
- Added `Game.save_dir` and the `SaveFormatError` exception.
- Isolated players are now seeded. With `player_isolation="process"`, the game seeds the `random` module of every worker, and `numpy`'s legacy global generator if the bot has imported `numpy`, from the game's seed, the player's UID and the hand number, before every hand. Isolated bots that use random numbers make the same decisions in games with the same seed, including games that were saved and resumed.

### Changed

- `PokerRules` can now be read back from JSON. Before, the `Street` keys of `DealingRules.board_deal_pattern` failed to validate after a round trip through JSON.

### Security

- Saved games are created readable by their owner only, because the checkpoint of a running game predicts the next cards. Players isolated in worker processes run as the same user and can still read them: keep saves of games with untrusted bots out of their reach.

## [0.7.0] - 2026.11.20

### Added

- Added `uid` and `ts` fields to the `GameState` class.
- Added `GAME_STATE_CHANGED` event type to `GameEventType`. This event is emitted every time the game state transitions to a new instance and carries a `before`/`after` payload with the full serialized `GameState` before and after the change.
- Added `EventBus.has_subscribers(event_type)` method that returns `True` if at least one handler is subscribed to the given event type.
- Added `all_stacks_at_game_start` property to the `Game` class.
- Added `PlayerSnapshot` frozen Pydantic model (fields: `uid`, `name`, `state`) that captures observable player data at a point in time, decoupled from strategy logic.
- Added `Game.get_player_snapshot(uid)` helper method that returns the current `PlayerSnapshot` for a player by UID or player object.
- Added `PlayerView`, a read-only, per-seat view of the game that players receive instead of the `Game` itself. It exposes `state` (with the holdings of other players removed until they are revealed at showdown), `rules`, `history`, `holding`, `me` and `get_player_snapshot()`.
- Added `Game.get_player_view(player)` method that returns the `PlayerView` of a player.
- Added the `redact_state` and `redact_event` functions and the `EventHistoryView` class to the new `maverick.playerview` module.
- Added optional process isolation for players. With `Game(player_isolation="process")`, every player runs in its own worker process and can't reach the engine, the deck or the hole cards of other players, not even through interpreter introspection. Failing, hanging or crashing isolated players fold instead of stopping the game.
- Added the `decision_timeout` argument to `Game`, which limits how long an isolated player may take for a decision.
- Added the `PlayerIsolation` enumeration, and the `maverick.config` module with `IsolationSettings` and `resolve_settings`. The isolation settings can also be set with the `MAVERICK_PLAYER_ISOLATION` and `MAVERICK_DECISION_TIMEOUT` environment variables, or in the `[tool.maverick]` table of `pyproject.toml`. Arguments take priority over environment variables, which take priority over `pyproject.toml`.
- Added `Game.close()`, `Game.settings`, and support for using `Game` as a context manager.
- Added the optional `Player.export_state()` and `Player.import_state(state)` hooks, and `Game.get_player_state(player)` and `Game.set_player_state(player, state)`. `export_state` returns everything needed to restore the player as a JSON-serializable `dict`, such as statistics it collects while playing, and `import_state` restores it. This works the same in both isolation modes, and is the way to get data out of a player isolated in a worker process and back in. The last export of an isolated player stays available after its worker has stopped.
- Added the `seed` argument and the `seed` property to `Game`. Every game now has its own random number generator, which shuffles the deck and draws the first button. Games with the same seed, players and decisions deal the same cards.
- Added an optional `rng` argument to `Deck.build`, `Deck.standard_deck`, `Deck.shuffle` and `Deck.deal`.

### Changed

- The game no longer uses the global `random` module to shuffle and deal. Players that use random numbers no longer change the cards that are dealt. Seeding `random` before creating a game is still reproducible, because the game draws its seed from it by default, but seeding it after the game has been created no longer affects the cards: pass `seed` to `Game` instead.
- Eliminated players are now **retained** in `game.state.players` with `state_type=PlayerStateType.ELIMINATED` for the full game duration. Previously, players whose stack reached zero were immediately removed from `game.state.players` after each hand. Code that needs only active or eligible players should use `game.state.get_active_players()` or `game.state.get_players_in_hand()`.
- **Breaking (minor):** `PLAYER_LEFT` is no longer emitted when a player is eliminated. Elimination is exclusively signalled by the `PLAYER_ELIMINATED` event. Code that listened to `PLAYER_LEFT` to detect eliminations should switch to `PLAYER_ELIMINATED`.
- **Breaking:** `GameState.community_cards` type changed from `list[Card]` to `tuple[Card, ...]`. This makes the immutability intent explicit and prevents in-place mutation at the type level. Code that relies on `community_cards` being a `list` (e.g. calling `.append()` or `.extend()` on it) must be updated.
- `GAME_STATE_CHANGED` is now emitted when community cards are dealt (flop, turn, and river). Previously, the deal methods mutated the card list in-place, bypassing `_update_state` and suppressing the event.
- The `is_betting_round_complete` function of the `GameState` class has been turned into a property.
- `GameState` is now a fully immutable (frozen) Pydantic model. Direct attribute assignment raises a `ValidationError`. All state mutations are performed internally via `model_copy`.
- `PlayerState` is now a fully immutable (frozen) Pydantic model. Direct attribute assignment raises a `ValidationError`. All player-level mutations in the game engine now go through `Game._update_player_state`, which replaces the `PlayerState` via `model_copy` and propagates the change by calling `_update_state`. This ensures `GAME_STATE_CHANGED` is emitted after every logical player state change (fold, all-in transition, stack deduction, stack gain, etc.).
- **Breaking:** `GameState.players` type changed from `list[PlayerLike]` to `list[PlayerSnapshot]`. Each element now contains only observable data (`uid`, `name`, `state`); live strategy objects are no longer stored inside `GameState`. Code that accesses `game.state.players[i].decide_action(...)` or player-specific attributes (e.g. custom `event_counter`) must be updated to obtain the strategy object via `game._strategies[uid]` or subscribe to game events.
- **Breaking:** `Table._seats` now stores player UIDs (`str`) instead of live player objects. `table[seat]` returns a `str` UID or `None`. `Table.seat_player` and `Table.remove_player` no longer mutate `player.state`; seat information is managed exclusively through `PlayerSnapshot` in `GameState`.
- **Breaking:** `Table.next_occupied_seat(active=True)` replaced by `Table.next_occupied_seat(active_uids=...)`. Callers must explicitly pass the set of active player UIDs obtained from `{s.uid for s in game.state.get_active_players()}`.
- **Breaking:** `Player` is now a pure strategy object. The `state` constructor parameter and `state` instance attribute have been removed. All player state lives exclusively in `GameState.players` as `PlayerSnapshot` entries. Code that previously passed `state=PlayerState(stack=...)` to a player constructor must instead pass it to `Game.add_player(player, state=PlayerState(stack=...))`. Code that previously read `player.state.stack` must use `game.get_player_snapshot(player).state.stack` or iterate `game.state.players`.
- **Breaking:** `Game.add_player()` now accepts an optional keyword-only `state` parameter (`PlayerState | dict | None`) that sets the player's initial state. The initial stack/seat previously carried on the player object must now be supplied here.
- **Breaking:** `PlayerLike` protocol no longer includes a `state` attribute.
- **Breaking:** `Player.to_dict()` no longer includes a `"state"` key in the returned dictionary.
- `Game._update_player_state` no longer synchronises the strategy object's `state` attribute. State is now the exclusive responsibility of `GameState`.
- `Game.get_player_snapshot()` now accepts either a UID string or a `PlayerLike` object (in addition to the previous UID-only form).
- `Game._strategies` dict holds all live strategy objects keyed by player UID; `Game.add_player` populates it, `Game.remove_player` clears the entry.
- All built-in player strategies (`FoldBot`, `CallBot`, `AggressiveBot`, and all archetype bots) updated to retrieve their current state via `game.get_player_snapshot(self.uid)` instead of `self.state`.
- `GameState.get_active_players()` and `GameState.get_players_in_hand()` now return `list[PlayerSnapshot]`.
- **Breaking:** `Player.decide_action` and the player event hooks (`on_event` and `on_<event_type>`) now receive a `PlayerView` as their `game` argument instead of the live `Game` instance. Strategies that only use `game.state`, `game.rules` and `game.get_player_snapshot()` keep working; code that relied on other `Game` members (e.g. `game.deck`, `game.table`, `game.subscribe`) from inside a player must be updated.
- **Breaking:** `Player.game` now returns the most recent `PlayerView` the player received instead of the `Game`, and `Player.state` reads from that view.
- **Breaking:** Player event hooks receive a copy of each event; `GAME_STATE_CHANGED` payloads delivered to players have the unrevealed holdings of other players removed.
- **Breaking:** `Card` is now an immutable (frozen) Pydantic model.
- **Breaking:** `deck` has been removed from `GameState`. The active deck is now held by `Game._deck` and exposed via the read-only `game.deck` property. Code that previously accessed `game.state.deck` must be updated to use `game.deck`.

### Security

- Players can no longer access hidden information through the game object passed to them: the hole cards of other players, the remaining deck, the strategy objects of other players and the engine internals are not reachable from a `PlayerView`.

## [0.6.0] - 2026.03.20

### Added

- The `PlayerAction` class has a new `payload` field that allows passing an arbitrary dictionary associated with the decision of a player.
- The `PlayerAction` class has a new `decision_time_seconds` field that records how long (in seconds) the player took to make their decision. The game engine sets this automatically; it defaults to `None`.

### Changed

- Harmonized player identifier naming convention: `Player.id` → `Player.uid`, `PlayerAction.player_id` → `PlayerAction.player_uid`, `GameEvent.player_id` → `GameEvent.player_uid`, and `PlayerLike.id` → `PlayerLike.uid`. All internal usages in `game.py`, `table.py`, and all built-in player classes have been updated to the canonical `uid`/`player_uid` names.

### Deprecated

- `Player.id` instance attribute is deprecated; use `Player.uid` instead. The `id` property still works but emits a `DeprecationWarning`.
- `Player.__init__(id=...)` parameter is deprecated; use `uid=` instead. Passing `id=` still works but emits a `DeprecationWarning`.
- `PlayerAction.player_id` field is deprecated; use `player_uid` instead. Constructing with `player_id=` and accessing `.player_id` still work but emit a `DeprecationWarning`.
- `GameEvent.player_id` field is deprecated; use `player_uid` instead. Constructing with `player_id=` and accessing `.player_id` still work but emit a `DeprecationWarning`.
- `PlayerLike.id` protocol attribute is deprecated; use `uid` instead.

## [0.5.1] - 2026.03.18

### Added

- Added a `game_uid` read-only property to the `Game` class that exposes a unique identifier (32-character hex UUID) for each game session. A new `game_uid` is generated every time the `GAME_STARTED` event is processed, so reusing a `Game` instance across multiple sessions always produces a fresh identifier. The value is `None` before `start()` is called.

## [0.4.0] - 2026.02.22

### Added

- Added `cls_uid` class attribute to all player classes for unique identification and runtime lookup via `Player.get_by_uid()`.

## [0.3.0] - 2026.02.14

- Added new positional properties to `Game`: `button`, `small_blind`, and `big_blind`.
- Extended `GameState` with `small_blind_position` and `big_blind_position` fields.

## [0.2.3] - 2026.02.07

- Added `ELIMINATED` state to `PlayerStateType` enum for better player state tracking.

## [0.2.1] - 2026.01.25

### Fixed

- Handled edge case in game flow logic, where all players go either all-in or fold pre-flop.

## [0.2.0] - 2026.01.25

### Deprecated

- The `GameStateType` enum is deprecated, use `GameStage` instead. Also, the `state_type` field of `GameState` is also depracated. Use `GameState.stage` instead.

### Removed

- `SHOWDOWN` was removed from the streets in the `Street` enum.

### Added

- New event types added to the `GameEventType` class:
  - `SHOWDOWN_STARTED`
  - `BETTING_ROUND_STARTED`
  - `POT_WON`
  - `PLAYER_CARDS_REVEALED`
  - `PLAYER_ELIMINATED`

- New code was added to the `Game` class to emit the newly introduced events.

- `Table` class to manage seats and table related state.

- The `GameEvent` class has a new field called `stage`.

### Fixed

- Showdown logic was corrected, now it builds side pots correctly.

## [0.1.0] - 2026.01.22

This is the first release.
