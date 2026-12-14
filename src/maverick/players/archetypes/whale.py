from ...player import Player
from ...enums import ActionType
from ...playerdecision import PlayerRequest, PlayerResponse
from .._decision_compat import LegacyDecisionAdapter

__all__ = ["WhaleBot"]


class WhaleBot(LegacyDecisionAdapter, Player):
    """An extremely loose bot willing to gamble large sums.

    Uses hand strength evaluation but loves action and gambles anyway. Understands
    equity but the thrill of gambling overrides mathematical considerations. Makes
    huge bets regardless of hand strength.

    - **Key Traits:** Plays almost every hand, makes huge bets, gamblers mentality,
      ignores hand strength for action.
    - **Strengths:** Creates action, unpredictable, knows equity but doesn't care.
    - **Weaknesses:** Loses money quickly, plays too many weak hands despite knowing better.
    - **Common At:** High-stakes games, recreational millionaires.
    """

    cls_uid = "664c10aa04d34e0d8bfd2a7525539e9e"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Play extremely loose and gamble with large sums, using hand strength minimally."""
        game = request.game
        valid_actions = request.valid_actions
        min_raise_amount = request.min_raise_amount
        min_bet_amount = request.min_bet_amount
        # NOTE: WhaleBot doesn't rely on hand strength estimation. In fact it doesn't
        # even look at the cards at all. It loves action more than equity and plays everything.

        # Raise big - whale loves to gamble
        if ActionType.RAISE in valid_actions:
            # Huge raises
            raise_amount = min(
                max(min_raise_amount * 3, game.state.pot), request.max_amount
            )
            return PlayerResponse.raise_by(raise_amount)

        # Big bets
        if ActionType.BET in valid_actions:
            # Whale bets big
            bet_amount = min(game.state.pot, request.max_amount)
            if bet_amount < min_bet_amount * 3:
                bet_amount = min(min_bet_amount * 5, request.max_amount)
            return PlayerResponse.bet(bet_amount)

        # Calls everything (loves action)
        if ActionType.CALL in valid_actions:
            return PlayerResponse.call()

        # Even all-in doesn't scare a whale
        if ActionType.ALL_IN in valid_actions:
            return PlayerResponse.all_in()

        # Check if must
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        # Rarely folds
        return PlayerResponse.fold()
