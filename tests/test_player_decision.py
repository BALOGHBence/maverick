"""Tests for the request/response decision interface."""

import warnings

import pytest
from pydantic import ValidationError

from maverick import (
    ActionType,
    Game,
    GameEventType,
    Player,
    PlayerAction,
    PlayerDecision,
    PlayerLike,
    PlayerRequest,
    PlayerResponse,
    PlayerState,
)
from maverick.player import invoke_player_decision


class ScriptedPlayer(Player):
    def __init__(self, *, response, **kwargs):
        super().__init__(**kwargs)
        self.response = response
        self.requests = []
        self.events = []

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        self.requests.append(request)
        return self.response

    def on_event(self, event, game) -> None:
        if event.action is not None:
            self.events.append(event)


def prepared_game(response):
    game = Game(small_blind=1, big_blind=2, max_hands=1, first_button_position=0)
    player = ScriptedPlayer(uid="p1", name="P1", response=response)
    other = ScriptedPlayer(uid="p2", name="P2", response=PlayerResponse.fold())
    for p in (player, other):
        game.add_player(p, state=PlayerState(stack=100))
    game._initialize_game()
    game._start_new_hand()
    game._deal_hole_cards()
    game._post_blinds()
    return game, player, other


@pytest.mark.parametrize(
    "action", [ActionType.FOLD, ActionType.CHECK, ActionType.CALL, ActionType.ALL_IN]
)
def test_decision_normalizes_stray_amount_from_json(action):
    decision = PlayerDecision.model_validate(
        {"action_type": action.value, "amount": -1}
    )
    assert decision.amount is None


def test_decision_schema_offers_action_names():
    schema = PlayerDecision.model_json_schema()["properties"]["action_type"]
    assert schema["type"] == "string"
    assert schema["enum"] == [action.name for action in ActionType]


@pytest.mark.parametrize("value", ["RAISE", "raise", " Raise ", ActionType.RAISE.value])
def test_decision_accepts_action_names_and_values(value):
    decision = PlayerDecision.model_validate({"action_type": value, "amount": 40})
    assert decision.action_type is ActionType.RAISE


def test_decision_json_uses_names_and_python_dump_keeps_the_enum():
    decision = PlayerDecision.raise_by(40)
    assert decision.model_dump(mode="json") == {"action_type": "RAISE", "amount": 40}
    assert decision.model_dump()["action_type"] is ActionType.RAISE
    assert PlayerDecision.model_validate_json(decision.model_dump_json()) == decision


def test_recorded_actions_still_store_action_values():
    action = PlayerAction(player_uid="p1", action_type=ActionType.RAISE, amount=40)
    assert action.model_dump(mode="json")["action_type"] == ActionType.RAISE.value


def test_decision_normalizes_amount_when_action_is_given_by_name():
    decision = PlayerDecision.model_validate({"action_type": "CALL", "amount": 0})
    assert decision.amount is None


@pytest.mark.parametrize("value", ["SHOVE", "", 99])
def test_decision_rejects_unknown_actions(value):
    with pytest.raises(ValidationError):
        PlayerDecision.model_validate({"action_type": value})


@pytest.mark.parametrize("action", [ActionType.BET, ActionType.RAISE])
@pytest.mark.parametrize("amount", [None, 0, -1])
def test_bet_and_raise_require_positive_amount(action, amount):
    with pytest.raises(ValidationError):
        PlayerDecision(action_type=action, amount=amount)


def test_response_json_and_payload_validation():
    response = PlayerResponse.call(rationale="private", payload={"data": [1, True]})
    assert PlayerResponse.model_validate(response.model_dump(mode="json")) == response
    for value in ({1, 2}, object(), float("nan")):
        with pytest.raises(ValidationError):
            PlayerResponse.call(payload={"invalid": value})
    with pytest.raises(ValidationError):
        PlayerDecision(action_type=ActionType.CALL, player_uid="spoof")


@pytest.mark.parametrize(
    ("response", "no_bet", "expected"),
    [
        (PlayerResponse.fold(), False, 0),
        (PlayerResponse.check(), True, 0),
        (PlayerResponse.call(), False, 1),
        (PlayerResponse.bet(999), True, 99),
        (PlayerResponse.raise_by(999), False, 99),
        (PlayerResponse.all_in(), False, 99),
    ],
)
def test_engine_records_actual_chips(response, no_bet, expected):
    game, player, _ = prepared_game(response)
    if no_bet:
        game._update_state(current_bet=0)
        game._update_player_state(player, current_bet=0)
    game._take_action_from_current_player()
    event = next(e for e in reversed(game.history) if e.action is not None)
    assert event.action.amount == expected
    assert event.action.player_uid == player.uid
    assert event.action.decision_time_seconds is not None
    assert player.requests[0].max_amount == 99
    assert player.requests[0].game.player_uid == player.uid
    assert player.requests[0].can(response.decision.action_type)


def test_legacy_override_warning_and_identity():
    class NewParent(Player):
        def decide(self, request):
            return PlayerResponse.fold()

    class LegacyChild(NewParent):
        def decide_action(self, **kwargs):
            return PlayerAction(
                player_uid="spoof",
                action_type=ActionType.CALL,
                decision_time_seconds=1234,
            )

    game, _, _ = prepared_game(PlayerResponse.fold())
    player = LegacyChild(uid="p1", name="P1")
    game._strategies["p1"] = player
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DeprecationWarning)
        game._take_action_from_current_player()
    event = next(e for e in reversed(game.history) if e.action is not None)
    assert event.action.action_type == ActionType.CALL
    assert event.action.player_uid == "p1"
    assert event.action.decision_time_seconds != 1234
    assert len([w for w in caught if issubclass(w.category, DeprecationWarning)]) == 1


def test_legacy_warning_is_once_per_class():
    class Legacy(Player):
        def decide_action(self, **kwargs):
            return PlayerAction(player_uid="ignored", action_type=ActionType.FOLD)

    game, player, _ = prepared_game(PlayerResponse.fold())
    game._take_action_from_current_player()
    request = player.requests[0]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DeprecationWarning)
        invoke_player_decision(Legacy(uid="a", name="A"), request)
        invoke_player_decision(Legacy(uid="b", name="B"), request)
    assert len(caught) == 1
    assert "1.0.0" in str(caught[0].message)


def test_call_is_capped_by_remaining_stack():
    game, player, _ = prepared_game(PlayerResponse.call())
    game._update_state(current_bet=15)
    game._update_player_state(player, stack=3)
    game._take_action_from_current_player()
    action = next(e.action for e in reversed(game.history) if e.action is not None)
    assert action.action_type == ActionType.CALL
    assert action.amount == 3
    assert player.requests[0].call_amount == 3


def test_legacy_call_amount_remains_uncapped():
    class Legacy(Player):
        def decide_action(self, *, call_amount, **kwargs):
            self.call_amount = call_amount
            return PlayerAction(player_uid=self.uid, action_type=ActionType.CALL)

    game, _, _ = prepared_game(PlayerResponse.fold())
    player = Legacy(uid="p1", name="P1")
    game._strategies["p1"] = player
    game._update_state(current_bet=15)
    game._update_player_state(player, stack=3)
    with pytest.warns(DeprecationWarning):
        game._take_action_from_current_player()
    assert player.call_amount == 14
    action = next(e.action for e in reversed(game.history) if e.action is not None)
    assert action.amount == 3


def test_mutated_response_with_non_json_payload_folds():
    response = PlayerResponse.call(payload={"nested": []})
    response.payload["nested"].append({1, 2})
    game, _, _ = prepared_game(response)
    with pytest.warns(UserWarning, match="failed to decide"):
        game._take_action_from_current_player()
    action = next(e.action for e in reversed(game.history) if e.action is not None)
    assert action.action_type == ActionType.FOLD
    assert action.amount == 0


def test_invalid_action_folds_with_zero_amount():
    game, _, _ = prepared_game(PlayerResponse.bet(10))
    with pytest.warns(UserWarning, match="action invalid"):
        game._take_action_from_current_player()
    action = next(e.action for e in reversed(game.history) if e.action is not None)
    assert action.action_type == ActionType.FOLD
    assert action.amount == 0


@pytest.mark.parametrize(
    "response",
    [object(), PlayerAction(player_uid="spoof", action_type=ActionType.CALL)],
)
def test_new_method_rejects_non_response_and_folds(response):
    game, _, _ = prepared_game(response)
    with pytest.warns(UserWarning, match="failed to decide"):
        game._take_action_from_current_player()
    action = next(e.action for e in reversed(game.history) if e.action is not None)
    assert action.action_type == ActionType.FOLD
    assert action.amount == 0


def test_exceptions_from_player_code_propagate():
    class Broken(ScriptedPlayer):
        def decide(self, request):
            raise RuntimeError("bug in the bot")

    game = Game(small_blind=1, big_blind=2, max_hands=1, first_button_position=0)
    for p in (
        Broken(uid="p1", name="P1", response=None),
        ScriptedPlayer(uid="p2", name="P2", response=PlayerResponse.fold()),
    ):
        game.add_player(p, state=PlayerState(stack=100))
    with pytest.raises(RuntimeError, match="bug in the bot"):
        game.start()


def test_legacy_action_that_is_not_a_valid_decision_folds():
    class LegacyRaiser(ScriptedPlayer):
        def decide_action(self, **_):
            return PlayerAction(player_uid=self.uid, action_type=ActionType.RAISE)

    game = Game(small_blind=1, big_blind=2, max_hands=1, first_button_position=0)
    game.add_player(
        LegacyRaiser(uid="p1", name="P1", response=None), state=PlayerState(stack=100)
    )
    game.add_player(
        ScriptedPlayer(uid="p2", name="P2", response=PlayerResponse.fold()),
        state=PlayerState(stack=100),
    )
    game._initialize_game()
    game._start_new_hand()
    game._deal_hole_cards()
    game._post_blinds()
    with pytest.warns(UserWarning, match="failed to decide"):
        game._take_action_from_current_player()
    action = next(e.action for e in reversed(game.history) if e.action is not None)
    assert action.action_type == ActionType.FOLD


def test_player_without_a_decision_method_is_abstract():
    class Base(Player):
        def helper(self) -> int:
            return 1

    class Concrete(Base):
        def decide(self, request):
            return PlayerResponse.fold()

    class Legacy(Base):
        def decide_action(self, **_):
            return PlayerAction(player_uid=self.uid, action_type=ActionType.FOLD)

    for cls in (Player, Base):
        with pytest.raises(TypeError, match="abstract"):
            cls(name="x")
    assert Concrete(name="c").helper() == 1
    assert Legacy(name="l").helper() == 1


def test_private_metadata_in_hooks_and_history_even_after_showdown():
    class CheckCall(ScriptedPlayer):
        def decide(self, request):
            if request.can(ActionType.CHECK):
                return PlayerResponse.check(rationale="secret", payload={"x": [1]})
            return PlayerResponse.call(rationale="secret", payload={"x": [1]})

    game = Game(small_blind=1, big_blind=2, max_hands=1, first_button_position=0)
    players = [
        CheckCall(uid="p1", name="P1", response=None),
        CheckCall(uid="p2", name="P2", response=None),
    ]
    for player in players:
        game.add_player(player, state=PlayerState(stack=100))
    game.start()
    assert any(e.type == GameEventType.PLAYER_CARDS_REVEALED for e in game.history)
    for player in players:
        for events in (player.events, player.game.history):
            actions = [e.action for e in events if e.action is not None]
            assert {a.player_uid for a in actions} == {"p1", "p2"}
            for action in actions:
                if action.player_uid == player.uid:
                    assert action.rationale == "secret"
                    assert action.payload == {"x": [1]}
                else:
                    assert action.rationale is None
                    assert action.payload == {}
    assert all(
        e.action.rationale == "secret" and e.action.payload == {"x": [1]}
        for e in game.history
        if e.action is not None
    )


def test_new_duck_player_satisfies_protocol():
    class Duck:
        uid = "duck"
        name = "Duck"

        def decide(self, request):
            return PlayerResponse.fold()

    assert isinstance(Duck(), PlayerLike)
