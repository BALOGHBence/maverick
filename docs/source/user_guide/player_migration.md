---
myst:
  html_meta:
    description: "Migrate custom Maverick players from decide_action to the PlayerRequest and PlayerResponse API."
---

# Migrating to the Player Decision API

Maverick 0.12 introduces a single request/response interface for custom players:
`decide(request: PlayerRequest) -> PlayerResponse`. The old `decide_action`
method continues to run temporarily, but emits a `DeprecationWarning` once per
player class. It is scheduled for removal in 1.0.0.

## Update the player method

The old method received the view and betting limits as separate keyword
arguments, and returned a `PlayerAction`:

```python
def decide_action(
    self,
    *,
    game: PlayerView,
    valid_actions: list[ActionType],
    min_raise_amount: int,
    call_amount: int,
    min_bet_amount: int,
) -> PlayerAction:
    if ActionType.CALL in valid_actions:
        return PlayerAction(player_uid=self.uid, action_type=ActionType.CALL)
    return PlayerAction(player_uid=self.uid, action_type=ActionType.FOLD)
```

Implement `decide` with a {class}`~maverick.playerdecision.PlayerRequest`
instead. Use `request.game` for the same read-only player view, and
`request.can(...)` or `request.valid_actions` to check the available actions:

```python
from maverick.enums import ActionType
from maverick.playerdecision import PlayerRequest, PlayerResponse


def decide(self, request: PlayerRequest) -> PlayerResponse:
    if request.can(ActionType.CALL):
        return PlayerResponse.call()
    return PlayerResponse.fold()
```

`PlayerRequest` provides:

| Field | Meaning |
|---|---|
| `game` | This player's read-only `PlayerView`; it does not expose the live `Game` or deck. |
| `valid_actions` | Tuple of action types legal for this decision. |
| `call_amount` | Chips to add now to call, capped at `max_amount`. |
| `min_bet_amount` | Chips to add now for a minimum bet. |
| `min_raise_amount` | Chips to add now for a minimum raise, including any call amount. |
| `max_amount` | Maximum chips the player can add now (the remaining stack). |

All amounts are chip deltas from the stack into the pot, not total bet sizes.
`request.can(action_type)` is a convenience check against `valid_actions`.

## Return a response, not an action record

`PlayerResponse` is the player-facing return type. It contains a
`PlayerDecision`, plus optional `rationale` and `payload`. Convenience
constructors keep simple strategies concise:

```python
return PlayerResponse.bet(25)
return PlayerResponse.raise_by(40, rationale="Strong draw", payload={"equity": 0.71})
```

`PlayerDecision` represents only the choice: an `action_type` and an optional
`amount`. BET and RAISE require a positive amount; other actions do not use an
amount, so any supplied amount is normalized away. Raw integer enum values from
JSON are converted to `ActionType`. The game engine still validates whether the
requested wager meets the current limits and the player's stack.

Do not create a `PlayerAction` in new player code. The engine creates it from
the request and response, and supplies its own `player_uid` and measured
`decision_time_seconds`. `PlayerAction` remains the recorded action in events,
history, replays and saved games.

There are now two different amount meanings:

- `PlayerDecision.amount` is the requested chips-to-add amount for BET or RAISE.
- `PlayerAction.amount` records the chips that actually moved for every action:
  0 for FOLD and CHECK, the call amount capped by the stack for CALL, the
  remaining stack for ALL_IN, and the wager for BET or RAISE. Old replay data
  may still contain `None`.

`PlayerAction` is frozen. Code that used to mutate a recorded action should
instead create or retain separate application data.

## Keep rationale and payload private

Use `rationale` for short human-readable reasoning and `payload` for
machine-readable metadata such as model IDs, token usage or an equity estimate.
Payload values must be JSON-compatible in both isolation modes. In process
isolation, the full response must also fit the existing 1 MB worker-message
limit.

The acting player can see its own rationale and payload in its event hooks and
history. Other players receive events with `rationale=None` and `payload={}`,
including after showdown. Trusted external `EventBus` listeners, game history,
transcripts, replays and saved games retain the full records. Treat these
external records as private if the metadata is sensitive.

For example:

```python
return PlayerResponse.call(
    rationale="The pot odds justify a call.",
    payload={"model": "example-model", "tokens": 143},
)
```

## LLM structured output

Use `PlayerDecision` as the structured-output schema when the model only needs
to choose an action. It deliberately excludes identity, timing, rationale and
payload:

```python
from maverick.playerdecision import PlayerDecision, PlayerResponse

decision = client.responses.parse(
    model=model,
    input=prompt,
    text_format=PlayerDecision,
).output_parsed
return PlayerResponse(decision=decision, payload={"tokens": usage.total_tokens})
```

If the model should also explain its choice, define an application-specific
output model containing a rationale and a `PlayerDecision`, then wrap both in
`PlayerResponse`. Keep payload metadata outside the model schema; a free-form
dictionary is not needed in strict structured-output schemas. See the
{doc}`LLM player example <../examples/llm_as_player>` for a complete example.

## Compatibility and typing

During the deprecation period, the engine calls `decide` when a player
implements it. Otherwise it dispatches to `decide_action` and emits a warning
once per legacy class. The compatibility adapter passes the original,
uncapped `call_amount` to `decide_action`; only `PlayerRequest.call_amount` is
capped at the player's stack. A legacy `PlayerAction` return is also accepted
and converted to a response; its `player_uid` and `decision_time_seconds` are
ignored in favor of engine-owned values. New-style `decide` methods must
return a `PlayerResponse`.

The `PlayerLike` protocol now requires `decide`. An object that only implements
`decide_action` can use the engine's compatibility path for now, but does not
satisfy the protocol for static type checking. Update duck-typed players too.

For more on wager sizing, see {doc}`betting_rules`; for worker-process behavior,
see {doc}`player_isolation`.
