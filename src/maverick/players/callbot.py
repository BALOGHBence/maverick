from ..player import Player
from ..enums import ActionType
from ..playerdecision import PlayerRequest, PlayerResponse
from ._decision_compat import LegacyDecisionAdapter

__all__ = ["CallBot"]


class CallBot(LegacyDecisionAdapter, Player):
    """A passive bot that always calls or checks."""

    cls_uid = "b8fbd13c3e3248afa0e219107c38fc5a"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Always call or check if possible, otherwise fold."""
        valid_actions = request.valid_actions
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()
        elif ActionType.CALL in valid_actions:
            return PlayerResponse.call()
        return PlayerResponse.fold()
