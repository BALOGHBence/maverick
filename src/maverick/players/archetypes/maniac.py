from ...player import Player
from ...enums import ActionType
from ...playerdecision import PlayerRequest, PlayerResponse
from .._decision_compat import LegacyDecisionAdapter

__all__ = ["ManiacBot"]


class ManiacBot(LegacyDecisionAdapter, Player):
    """A bot that is ultra-aggressive and unpredictable.

    Has access to hand strength evaluation but largely ignores it in favor of
    maximum aggression. Plays almost every hand aggressively regardless of equity,
    creating chaos at the table.

    - **Key Traits:** Constant betting and raising, massive bluffs, ignores hand strength.
    - **Strengths:** Creates confusion and short-term chaos.
    - **Weaknesses:** Burns chips rapidly over time, poor equity management.
    - **Common At:** Short bursts in live and online play.
    """

    cls_uid = "59e513d214354d499983ede7741d6c8e"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Bet or raise aggressively at every opportunity, largely ignoring hand strength."""
        game = request.game
        valid_actions = request.valid_actions
        min_raise_amount = request.min_raise_amount
        min_bet_amount = request.min_bet_amount
        # NOTE: ManiacBot doesn't rely on hand strength estimation. In fact it doesn't
        # even look at the cards at all. It just plays everything aggressively.

        # Always try to raise first
        if ActionType.RAISE in valid_actions:
            # Maniac raises big - typically 2x minimum raise or 5x BB, whichever is larger
            # min_raise_amount is the minimum raise-by increment
            raise_by_amount = max(min_raise_amount * 2, game.state.big_blind * 5)
            raise_by_amount = min(raise_by_amount, request.max_amount)
            return PlayerResponse.raise_by(raise_by_amount)

        # Bet aggressively
        if ActionType.BET in valid_actions:
            bet_amount = min(min_bet_amount * 5, request.max_amount)
            return PlayerResponse.bet(bet_amount)

        # Will even go all-in on marginal situations
        if (
            ActionType.ALL_IN in valid_actions
            and request.max_amount <= game.state.pot * 2
        ):
            return PlayerResponse.all_in()

        # Call if can't raise or bet
        if ActionType.CALL in valid_actions:
            return PlayerResponse.call()

        # Even check is better than fold for a maniac
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        return PlayerResponse.fold()
