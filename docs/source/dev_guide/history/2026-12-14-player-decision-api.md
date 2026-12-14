---
myst:
  html_meta:
    description: "Documents the PlayerRequest and PlayerResponse decision interface and its migration path."
---

# Player decision request and response API

| | |
|---|---|
| **Date** | 2026-12-14 |
| **PR / Issues** | [#130](https://github.com/BALOGHBence/maverick/issues/130) |
| **Version** | 0.12.0 |
| **Breaking** | Yes |

## Summary

Player strategies now receive one `PlayerRequest` and return one
`PlayerResponse`. The engine constructs recorded `PlayerAction` objects from
those responses, so player identity and timing are engine-owned. Rationale and
payload are private to the acting player in player-facing views, and recorded
action amounts now describe chips actually moved. The old `decide_action`
contract remains supported with warnings until 1.0.0.

## Details

### Motivation

The prior decision interface spread context across keyword arguments and asked
players to construct an engine record containing engine-owned fields. It also
made structured LLM output cumbersome and allowed player payloads to be visible
to opponents.

### Changes

- Added the frozen `PlayerRequest`, `PlayerDecision` and `PlayerResponse`
  models in `maverick.playerdecision`.
- Added `decide(request)` as the player method, with a compatibility adapter
  for legacy `decide_action` players and legacy `PlayerAction` returns.
- Made the engine create recorded actions, redact another player's rationale
  and payload from player-facing events, and record actual transaction amounts.
- Updated the user and developer documentation, examples and agent skills.

### Breaking changes and migration

Other players' action payloads are now redacted, `PlayerAction.amount` is
populated with chips moved for every action, actions are frozen, response
payloads must be JSON-compatible, and the `PlayerLike` protocol requires
`decide`. See the {doc}`player migration guide <../../user_guide/player_migration>`
and {doc}`design decisions <../design_decisions>`.

### Design decisions and alternatives considered

The request groups decision context without changing the existing
`PlayerView` security boundary. The response separates the player's choice,
optional private rationale and optional JSON metadata from `PlayerAction`,
which remains the engine's canonical record. The rationale and payload
redaction policy and ownership of action fields are recorded in
{doc}`design decisions <../design_decisions>`.

### Testing

Documentation and examples were updated to describe the new contract. Model
and engine behavior is covered by the implementation's focused tests.

### Follow-ups and known limitations

`decide_action`, legacy `PlayerAction` returns, the `player_id` alias and
`ClosedDict` remain temporary compatibility features and are scheduled for
removal in 1.0.0.
