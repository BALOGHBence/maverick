---
myst:
  html_meta:
    description: "GameTranscriber reports each player's current stack, and Game.start() rejects players without chips with a clear error."
---

# Current stacks in the transcript and a clear error for players without chips

| | |
|---|---|
| **Date** | 2026-12-10 |
| **PR / Issues** | #120 |
| **Version** | Unreleased |
| **Breaking** | No |

## Summary

`GameTranscriber` printed the same "Remaining stack" after every action, the stack each
player had when the transcriber started listening. It cached the players' snapshots once,
but `PlayerSnapshot` is frozen and the game replaces it on every change, so the cached
copies never updated. The transcriber now looks up the current snapshot in the game state
for every event. Separately, `Game.start()` now raises a clear `ValueError` when a player
has no chips; before, such a game crashed with a `TypeError` while assigning the blinds.

## Details

### Changes

- `src/maverick/listeners/game_transcriber.py`: the `uid_to_player` cache and
  `_register_players()` are replaced by `_get_player(game, uid)`, which reads the live
  `game.state`. This also fixes a `KeyError`, logged and swallowed by the event bus, for
  players added after `listen()`.
- `src/maverick/game.py`: `start()` checks that every player has a positive stack before
  the first hand, and names the players that don't. Resuming a loaded game is not
  affected.
- `tests/test_game_transcriber.py`: the stack after an action, and a player added after
  `listen()`.
- `tests/test_game.py`: the new error, and a full game without `first_button_position`,
  which no test ran before.

### Design decisions and alternatives considered

- **Look up instead of refresh.** Rebuilding the cache on every event would work, but a
  lookup in the live state is simpler and can't go stale. Tables are small, so the
  linear search is negligible.
- **Reject at start rather than skip.** Players with no chips could be marked as
  eliminated before the first hand instead. A zero stack at the start of a game is almost
  always a setup mistake, for example passing `stack=` to the player's constructor
  instead of `state=PlayerState(stack=...)`, so failing loudly is more helpful.

### Follow-ups and known limitations

- `Player.__init__` accepts unknown keyword arguments and ignores them, which is how
  `CallBot(name=..., stack=1000)` silently creates a player without chips. Warning about
  them would catch the mistake earlier.
