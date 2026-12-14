from ...player import Player
from ...enums import ActionType
from ...playerdecision import PlayerRequest, PlayerResponse
from ...utils import estimate_holding_strength
from .._decision_compat import LegacyDecisionAdapter

__all__ = ["GTOBot"]


class GTOBot(LegacyDecisionAdapter, Player):
    """A bot with strategy driven by game-theory optimal solutions.

    Uses hand strength evaluation to implement balanced, theoretically sound play.
    Makes decisions based on hand equity with consistent bet sizing and balanced ranges.
    Aims to be unexploitable by mixing actions appropriately.

    - **Key Traits:** Balanced ranges, mixed strategies, uses hand equity for optimal play.
    - **Strengths:** Extremely difficult to exploit, mathematically sound.
    - **Weaknesses:** May underperform in soft, highly exploitative games.
    - **Common At:** Mid-to-high stakes online.
    """

    cls_uid = "ef7bc5f2eca24a09b25b1daeb0056353"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Play balanced, theoretically sound poker using hand strength evaluation."""
        game = request.game
        valid_actions = request.valid_actions
        min_raise_amount = request.min_raise_amount
        call_amount = request.call_amount
        min_bet_amount = request.min_bet_amount
        snapshot = game.get_player_snapshot(self.uid)
        # Evaluate hand strength
        private_cards = snapshot.state.holding.cards
        community_cards = game.state.community_cards

        # Get hand equity
        if community_cards:
            hand_equity = estimate_holding_strength(
                private_cards,
                community_cards=community_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=1000,
                n_players=len(game.state.get_players_in_hand()),
            )
        else:
            # Pre-flop estimation
            hand_equity = estimate_holding_strength(
                private_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=400,
                n_players=len(game.state.get_players_in_hand()),
            )

        # GTO thresholds for balanced play
        strong_hand = hand_equity > 0.65
        medium_hand = hand_equity > 0.45

        # Standard GTO bet sizing - typically 50-75% pot
        pot_bet = int(game.state.pot * 0.66)

        # Bet with balanced sizing when strong
        if ActionType.BET in valid_actions and strong_hand:
            bet_amount = min(max(pot_bet, min_bet_amount), request.max_amount)
            return PlayerResponse.bet(bet_amount)

        # Raise with proper sizing when strong
        if ActionType.RAISE in valid_actions and strong_hand:
            # GTO raises are typically 2.5-3x the current bet
            # min_raise_amount is the minimum raise-by increment
            # Calculate raise-to target (2x current bet), then convert to raise-by increment
            raise_to_target = game.state.current_bet * 2
            raise_by_amount = raise_to_target - snapshot.state.current_bet
            # Ensure we meet minimum raise requirement
            raise_by_amount = max(raise_by_amount, min_raise_amount)
            # Cap at stack
            raise_by_amount = min(raise_by_amount, request.max_amount)
            return PlayerResponse.raise_by(raise_by_amount)

        # Call with proper odds and medium+ hands
        if ActionType.CALL in valid_actions and medium_hand:
            # GTO calling requires proper pot odds
            if (
                call_amount <= request.max_amount
                and game.state.current_bet - snapshot.state.current_bet
                <= request.max_amount
                and call_amount <= game.state.pot
            ):
                return PlayerResponse.call()

        # Check in balanced way
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        # Fold when no good option
        return PlayerResponse.fold()
