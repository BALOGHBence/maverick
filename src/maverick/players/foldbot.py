from ..player import Player
from ..enums import ActionType
from ..playerdecision import PlayerRequest, PlayerResponse
from ._decision_compat import LegacyDecisionAdapter

__all__ = ["FoldBot"]


class FoldBot(LegacyDecisionAdapter, Player):
    """A passive bot that always folds when possible."""

    cls_uid = "102fbcd28bf74c598c0eefefed39e070"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Always call or check if possible, otherwise fold."""
        valid_actions = request.valid_actions
        if ActionType.FOLD in valid_actions:
            return PlayerResponse.fold()
        elif ActionType.CHECK in valid_actions:
            return PlayerResponse.check()
        assert False, "FoldBot has no valid actions to take."
