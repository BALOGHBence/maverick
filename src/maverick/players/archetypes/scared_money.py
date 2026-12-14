from ...player import Player
from ...enums import ActionType
from ...playerdecision import PlayerRequest, PlayerResponse
from ...utils import estimate_holding_strength
from .._decision_compat import LegacyDecisionAdapter

__all__ = ["ScaredMoneyBot"]


class ScaredMoneyBot(LegacyDecisionAdapter, Player):
    """A bot that plays too cautiously due to being under-rolled for the stakes.

    Uses hand strength evaluation but requires extremely high equity to play.
    Even with strong hands, plays scared and folds to any significant pressure
    due to risk aversion.

    - **Key Traits:** Risk-averse, small bets, folds easily to pressure, requires premium equity.
    - **Strengths:** Survives longer, uses hand strength conservatively.
    - **Weaknesses:** Misses value opportunities, easily exploited, too scared even with strong equity.
    - **Common At:** Players playing above their bankroll.
    """

    cls_uid = "f2756fdf666e47bda99bdfb14b9af9f8"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Play scared, risk-averse poker even with good hand strength."""
        game = request.game
        valid_actions = request.valid_actions
        call_amount = request.call_amount
        min_bet_amount = request.min_bet_amount
        snapshot = game.get_player_snapshot(self.uid)
        # Evaluate hand strength but be too scared to use it
        private_cards = snapshot.state.holding.cards
        community_cards = game.state.community_cards

        # Get hand equity but still play scared
        if community_cards:
            hand_equity = estimate_holding_strength(
                private_cards,
                community_cards=community_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=300,
                n_players=len(game.state.get_players_in_hand()),
            )
        else:
            hand_equity = estimate_holding_strength(
                private_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=150,
                n_players=len(game.state.get_players_in_hand()),
            )

        # Scared money requires very high equity
        premium_hand = hand_equity > 0.80  # Needs near nuts to play

        # Check whenever possible (free card)
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        # Only calls very small amounts, even with decent equity
        if ActionType.CALL in valid_actions and premium_hand:
            # Scared money only calls tiny amounts
            if (
                call_amount <= game.state.big_blind
                and call_amount <= request.max_amount * 0.05
            ):
                return PlayerResponse.call()

        # Makes tiny bets when forced to bet, even with strong hands
        if ActionType.BET in valid_actions and premium_hand:
            # Min bet only
            bet_amount = min(min_bet_amount, request.max_amount)
            return PlayerResponse.bet(bet_amount)

        # Almost never raises (too scared)
        # Folds to any significant pressure
        return PlayerResponse.fold()
