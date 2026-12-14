from ..player import Player
from ..enums import ActionType
from ..playerdecision import PlayerRequest, PlayerResponse
from ._decision_compat import LegacyDecisionAdapter

__all__ = ["AggressiveBot"]


class AggressiveBot(LegacyDecisionAdapter, Player):
    """An aggressive bot that frequently bets and raises."""

    cls_uid = "06b62659dd7543fabd500d0b19ae3ecb"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Bet or raise aggressively."""
        game = request.game
        valid_actions = request.valid_actions
        min_raise_amount = request.min_raise_amount
        min_bet_amount = request.min_bet_amount
        # Try to raise if possible
        if ActionType.RAISE in valid_actions:
            # Use minimum raise increment
            if min_raise_amount <= request.max_amount:
                return PlayerResponse.raise_by(min_raise_amount)

        # Otherwise bet if possible
        if ActionType.BET in valid_actions:
            bet_amount = max(min_bet_amount, game.state.big_blind * 2)
            if bet_amount <= request.max_amount:
                return PlayerResponse.bet(bet_amount)

        # Call if we can't bet/raise
        if ActionType.CALL in valid_actions:
            return PlayerResponse.call()

        # Check if possible
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        # Otherwise fold
        return PlayerResponse.fold()
