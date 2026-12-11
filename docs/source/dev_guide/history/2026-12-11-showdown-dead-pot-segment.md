---
myst:
  html_meta:
    description: "The showdown refunds or awards a pot layer that only folded players paid into, instead of raising a RuntimeError."
---

# Pot layers paid only by folded players

| | |
|---|---|
| **Date** | 2026-12-11 |
| **PR / Issues** | #125, #124 |
| **Version** | Unreleased |
| **Breaking** | No |

## Summary

The showdown splits the pot into layers by contribution level. When only folded players
had paid into a layer, it raised `RuntimeError: No eligible players for a pot segment.`
and the game stopped without paying out the hand. The usual trigger was a big blind
all-in for less than the small blind, followed by the small blind folding. Long games hit
it often, because stacks get small. Now a layer paid in by a single player goes back to
that player, even if they folded. A layer that several folded players paid into goes to
the best hand still in the pot.

## Details

### Motivation

Reported in #124. In bot-vs-bot runs, about 1 in 20 games of 100 hands and 1 in 2 games
of 400 hands stopped with the error.

### Changes

- `src/maverick/game.py`, `_handle_showdown()`: the refund of an uncalled top layer to its
  only contributor already existed, but the eligibility check that raised came before it,
  so the refund was never reached for a folded contributor. The refund now comes first.
  A layer with two or more contributors, all of them folded, is treated as dead money
  for the players still in the hand instead of raising.
- `tests/test_rare_branches.py`: the reproduction from the issue, played as a full game,
  and a direct showdown where two folded players are the only contributors to a layer.

### Design decisions and alternatives considered

- **Dead money goes to the players still in the hand.** Every player still in the hand
  is eligible for the lowest layer, so the best of them wins that layer too. Giving them
  the dead layer is what happens at a real table, where folded chips stay in the pot.
- **No error for an unreachable state.** With correct betting rules, a layer with several
  contributors who all folded is probably unreachable. It is handled anyway, because a
  showdown that crashes loses the whole hand.

### Follow-ups and known limitations

- When the big blind is all-in for less than the small blind, the current bet becomes
  the big blind's short amount instead of the full big blind. Under the usual rule, the
  other players still have to call the full big blind. That is what leaves the folded
  small blind as the largest contributor in the reported case. It is described in #124
  but not fixed here.
