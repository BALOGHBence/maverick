from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Optional

from ..enums import ActionType
from ..playeraction import PlayerAction
from ..playerdecision import PlayerRequest, PlayerResponse

if TYPE_CHECKING:
    from ..playerview import PlayerView


class LegacyDecisionAdapter:
    """Keep direct calls to built-in bots' legacy method working."""

    def decide_action(
        self,
        *,
        game: Optional["PlayerView"] = None,
        valid_actions: Sequence[ActionType],
        min_raise_amount: int = 0,
        call_amount: int = 0,
        min_bet_amount: int = 0,
        **_: Any,
    ) -> PlayerAction:
        max_amount = 0
        if game is not None:
            snapshot = game.get_player_snapshot(self.uid)
            stack = getattr(snapshot.state, "stack", 0)
            if isinstance(stack, int):
                max_amount = stack
        request = PlayerRequest.model_construct(
            game=game,
            valid_actions=tuple(valid_actions),
            call_amount=call_amount,
            min_bet_amount=min_bet_amount,
            min_raise_amount=min_raise_amount,
            max_amount=max_amount,
        )
        response: PlayerResponse = self.decide(request)
        amount = response.decision.amount
        if response.decision.action_type == ActionType.ALL_IN:
            amount = max_amount
        return PlayerAction(
            player_uid=self.uid,
            action_type=response.decision.action_type,
            amount=amount,
        )
