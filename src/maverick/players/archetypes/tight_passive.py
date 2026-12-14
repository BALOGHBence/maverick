from ...player import Player
from ...enums import ActionType
from ...playerdecision import PlayerRequest, PlayerResponse
from ...utils import estimate_holding_strength
from .._decision_compat import LegacyDecisionAdapter

__all__ = ["TightPassiveBot"]


class TightPassiveBot(LegacyDecisionAdapter, Player):
    """A bot that plays very few hands and avoids big pots without premium holdings.

    Uses hand strength evaluation but plays passively even with strong hands.
    Requires very high equity to get involved and still prefers calling over raising
    even when ahead.

    - **Key Traits:** Folding, calling instead of raising, requires premium equity to play.
    - **Strengths:** Minimizes losses, uses hand strength conservatively.
    - **Weaknesses:** Misses value, extremely readable, too passive with strong hands.
    - **Common At:** Low-stakes live games.
    """

    cls_uid = "901a5f5a990a448b9fba7cd52129c1b8"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Play passively, avoiding raises and large bets even with good equity."""
        game = request.game
        valid_actions = request.valid_actions
        call_amount = request.call_amount
        snapshot = game.get_player_snapshot(self.uid)
        # Evaluate hand strength but still play too passively
        private_cards = snapshot.state.holding.cards
        community_cards = game.state.community_cards

        # Get hand equity but require premium to play
        if community_cards:
            hand_equity = estimate_holding_strength(
                private_cards,
                community_cards=community_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=400,
                n_players=len(game.state.get_players_in_hand()),
            )
        else:
            # Pre-flop estimation
            hand_equity = estimate_holding_strength(
                private_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=200,
                n_players=len(game.state.get_players_in_hand()),
            )

        # Tight passive requires very strong equity
        strong_hand = hand_equity > 0.60

        # Check is always preferred when free
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        # Call only if the amount is small relative to the pot and hand is strong
        if ActionType.CALL in valid_actions and strong_hand:
            # Only call if it's less than 10% of stack and pot is worth it
            if call_amount <= request.max_amount * 0.1:
                return PlayerResponse.call()

        # Fold in most other situations (never raises or bets, even with premium)
        return PlayerResponse.fold()
