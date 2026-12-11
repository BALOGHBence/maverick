---
myst:
  html_meta:
    description: "The last player who can still act must call or fold an unmatched all-in, and can no longer raise when every opponent is all-in."
---

# The last player able to act must respond to an all-in

| | |
|---|---|
| **Date** | 2026-12-11 |
| **PR / Issues** | #128, #127 |
| **Version** | 0.11.0 |
| **Breaking** | No |

## Summary

When a player went all-in and only one opponent could still act, the betting round ended
without asking that opponent anything. The board was dealt, and the part of the all-in
nobody had matched went back to the player who shoved, as a separate `POT_WON`. Now the
round only ends once that opponent has matched the current bet, so they are asked to call
or fold. A second change stops the same opponent from betting or raising, since nobody is
left to respond: when every other player in the hand is all-in, the valid actions are
fold, check or call, plus all-in only when it does not put in more than the call.

## Details

### Motivation

Reported in #127, from a real game log. Everyone folded to the small blind, who shoved
170. The big blind had 20 in and was never asked to act. The hand went to showdown for
40, and the 150 that nobody called came back to the small blind.

### Changes

- `src/maverick/state.py`, `GameState.is_betting_round_complete`: the round used to
  end whenever fewer than two players could act. It still ends when nobody can act. When
  exactly one player can act, it ends only if that player has matched the current bet.
  `Game._advance_to_next_player()` already picks a player who has acted but faces a call,
  so it needed no change.
- `src/maverick/game.py`, `Game._get_valid_actions()`: `BET` and `RAISE` are offered
  only if another player can still act. Without one, `ALL_IN` is offered only when the
  player's stack is no more than the call amount, which makes it an all-in call.
- `tests/test_betting_semantics.py`: the reproduction from the issue, and the valid
  actions of a player whose opponents are all all-in, with a stack that covers the call
  and with one that does not.

### Breaking changes and migration

No public API changed. A custom bot that ignores `valid_actions` and raises or shoves in
this spot is now folded, like any bot that picks an invalid action. Before, the extra
chips came back to it as an uncalled bet. All built-in players check `valid_actions`
first, so they are not affected.

### Design decisions and alternatives considered

- **No raise without an opponent who can respond.** This is the usual rule at a real
  table. The old behaviour lost no chips, since the uncalled part was refunded, but it
  produced actions and events that cannot happen in a real game.
- **All-in for no more than the call stays valid.** For a player whose stack does not
  cover the call, `ALL_IN` and `CALL` put in the same chips, so refusing one would only
  make bots that prefer `ALL_IN` fold a hand they could call.
