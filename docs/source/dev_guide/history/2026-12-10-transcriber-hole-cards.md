---
myst:
  html_meta:
    description: "GameTranscriber can list every player's hole cards when they are dealt, with the new show_hole_cards option, and now logs all-in actions."
---

# All hole cards and all-in actions in the game transcript

| | |
|---|---|
| **Date** | 2026-12-10 |
| **PR / Issues** | #121 |
| **Version** | Unreleased |
| **Breaking** | No |

## Summary

`GameTranscriber` only showed the hole cards that players revealed at showdown, so a
transcript could not be used to review how a hand was played by everyone, including the
players who folded. The new keyword-only option `show_hole_cards` adds a "Hole cards"
block to each hand, right after the cards are dealt, listing the cards of every player
dealt in. It defaults to `False`, so existing transcripts are unchanged. The
transcriber also skipped all-in actions entirely; it now logs them with the player's
total bet on the street.

## Details

### Changes

- `src/maverick/listeners/game_transcriber.py`: `GameTranscriber.__init__` takes
  `show_hole_cards: bool = False`. On `HOLE_CARDS_DEALT`, `_log_hole_cards()` writes the
  cards of every player with a holding. Eliminated players get no cards and are left out.
  The `match` on the action type gains an `ALL_IN` case, which had no branch before, and
  an exhaustive `case _` with `assert_never`, so a new `ActionType` is caught by type
  checkers and the `ALL_IN` case has no untaken fall-through branch.
- `tests/test_game_transcriber.py`: the cards are hidden by default, match the dealt
  cards when enabled, appear once per hand, and are not listed for eliminated players.
  An all-in is logged with the total bet and the empty stack, and a bet, which no test
  covered before.

### Design decisions and alternatives considered

- **Off by default.** A transcript is used as the game history in LLM prompts (see the
  `game_history_for_llm` example). With all hole cards in it, it would leak hidden
  information to the player reading it, so showing them must be a deliberate choice. The
  docstring warns about this.
- **All-in amount from the state.** `PLAYER_ACTION_TAKEN` carries the action as the
  player sent it, and an all-in may leave `amount` unset, since the game computes it
  from the stack. The line reports the player's `current_bet` after the action instead,
  matching how raises report the bet they raise to.
- **A flag rather than a subclass.** The transcriber is an external `EventBus` listener
  and already gets the full `Game`, so the cards are available without any change to
  the engine. A flag keeps a single transcript format.
