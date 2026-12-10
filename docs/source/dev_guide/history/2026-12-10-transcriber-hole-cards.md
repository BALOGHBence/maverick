---
myst:
  html_meta:
    description: "GameTranscriber can list every player's hole cards when they are dealt, with the new show_hole_cards option."
---

# All hole cards in the game transcript

| | |
|---|---|
| **Date** | 2026-12-10 |
| **PR / Issues** | #… |
| **Version** | Unreleased |
| **Breaking** | No |

## Summary

`GameTranscriber` only showed the hole cards that players revealed at showdown, so a
transcript could not be used to review how a hand was played by everyone, including the
players who folded. The new keyword-only option `show_hole_cards` adds a "Hole cards"
block to each hand, right after the cards are dealt, listing the cards of every player
dealt in. It defaults to `False`, so existing transcripts are unchanged.

## Details

### Changes

- `src/maverick/listeners/game_transcriber.py`: `GameTranscriber.__init__` takes
  `show_hole_cards: bool = False`. On `HOLE_CARDS_DEALT`, `_log_hole_cards()` writes the
  cards of every player with a holding. Eliminated players get no cards and are left out.
- `tests/test_game_transcriber.py`: the cards are hidden by default, match the dealt
  cards when enabled, appear once per hand, and are not listed for eliminated players.

### Design decisions and alternatives considered

- **Off by default.** A transcript is used as the game history in LLM prompts (see the
  `game_history_for_llm` example). With all hole cards in it, it would leak hidden
  information to the player reading it, so showing them must be a deliberate choice. The
  docstring warns about this.
- **A flag rather than a subclass.** The transcriber is an external `EventBus` listener
  and already gets the full `Game`, so the cards are available without any change to
  the engine. A flag keeps a single transcript format.

### Follow-ups and known limitations

- The transcriber does not log `ALL_IN` actions: the `match` on the action type has no
  case for them, so an all-in shows only the pot update that follows.
