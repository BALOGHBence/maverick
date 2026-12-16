---
myst:
  html_meta:
    description: "The game history example becomes the user guide page Transcribing Games, a new user guide page turns saved games into dimension and fact tables, and a new example shows an LLM player that remembers the game from its own perspective."
---

# Transcribing games and an LLM player with memory

| | |
|---|---|
| **Date** | 2026-12-14 |
| **PR / Issues** | [#132](https://github.com/BALOGHBence/maverick/pull/132) |
| **Version** | Unreleased |
| **Breaking** | No |

## Summary

The example "Create Game History for an LLM" only showed `GameTranscriber`, which is an
external listener with access to the full `Game`. Its transcript is written from the
table's point of view, so it can't be given to a player while the game runs, and the
title promised something the example did not deliver. The notebook is renamed to
"Transcribing Games", moves to the user guide and now presents the transcriber as a
tool for reviewing games. A new example, "LLM Player with Memory", shows an LLM player that builds its own history
of the game in its `on_event` hook, from the redacted `PlayerView`, and adds it to its
prompt. A new user guide page, "Games as Structured Data", goes beyond the event table of
the transcriber: it designs a star schema for games, rules, players, hands and actions,
fills it from saved games read with `Replay`, stores it in SQLite and queries it. No
library code changes, apart from a pointer in a docstring.

## Details

### Changes

- `docs/source/examples/game_history_for_llm.ipynb` moves to
  `docs/source/user_guide/transcribing_games.ipynb`. The introduction is rewritten, a
  note warns against giving the transcript to players and links to the new example, a
  cell explains `show_hole_cards`, and a closing cell links to `game_data`. The code
  cells and their outputs are unchanged.
- `docs/source/user_guide/game_data.ipynb` is new. It compares `GameTranscriber.event_dump`,
  `Game.history` and saved games as sources of data, and explains why the events alone
  are not enough. It then defines a star schema (`dim_rules`, `dim_game`, `dim_player`,
  `fact_seating`, `fact_hand`, `fact_hand_player`, `fact_action`, `fact_event`), builds
  it from four saved games in one pass over each `Replay`, checks that the chips add
  up, stores the tables in SQLite and computes bb/100, VPIP and PFR with SQL.
- `docs/source/examples/llm_player_with_memory.ipynb` is new. It defines a
  `PlayerTranscript` helper that turns events and `PlayerView` objects into compact
  lines of text, checks it with a `CallBot` subclass without calling an LLM, and then
  extends the player from `llm_as_player` with the transcript in its prompt. It ends
  with notes on prompt size, process isolation and information safety.
- `docs/source/user_guide/index.rst` lists the two user guide pages, and
  `docs/source/examples/index.rst` lists the new example instead of the old one.
- `llm_as_player.ipynb`, the `show_hole_cards` warning in
  `src/maverick/listeners/game_transcriber.py` and `CHANGELOG.md` link to the new
  example.

### Breaking changes and migration

None for the library. The old documentation URL `examples/game_history_for_llm` no
longer exists, since the docs have no redirect extension.

### Design decisions and alternatives considered

- **Transcripts and data sets in the user guide.** Recording and analysing games is
  something most users of the library do, using only its own classes
  (`GameTranscriber`, `Game.history`, `Replay`), so these pages are part of the user
  guide, next to the pages on events and saving games. The examples keep the pages
  that build something on top of the library, such as LLM players.
- **A helper in the notebook, not in the library.** A player-side transcriber could be
  added to `maverick.listeners`, but what goes into a prompt and how compact it should
  be depends on the model and the budget. Keeping it in the example lets users copy and
  adapt it. It could be promoted to the library later if the same code keeps being
  needed.
- **Built from `on_event`, not from `PlayerView.history`.** The events carry little
  detail on their own (a `FLOP_DEALT` event doesn't contain the cards), while the view
  passed to the hook holds the state at the time of the event. Both are redacted the
  same way, so neither can leak hidden information.
- **Saved games as the source of the data model.** `Game.history` and the transcriber
  only hold events, and an event doesn't carry its context (a `FLOP_DEALT` event
  doesn't contain the flop). A save stores the state after every event together with
  the rules, the seed and the seats, and can be read without the bots, so the guide
  builds the tables from `Replay`.
- **No helper in the library yet.** The tables and their columns are one reasonable
  design among several, so they stay in the guide, where users can copy and change them.
  The strategy of a player isn't in the save header, so `dim_player` is filled from
  the player objects.

### Testing

`game_data.ipynb` was executed and its outputs are stored; it asserts that the net result
of every player in every hand equals the chips won minus the chips put in, and that the
chips of every hand add up to zero. Run twice, it gives the same results. The parts of
`llm_player_with_memory.ipynb` that need no LLM were executed and their outputs are
stored. The LLM player was run against a fake OpenAI client to check the prompt and the
decision path. The cells that call a real model are left without outputs, as in
`llm_as_player`.
