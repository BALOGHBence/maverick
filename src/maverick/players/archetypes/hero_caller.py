from ...player import Player
from ...enums import ActionType
from ...playerdecision import PlayerRequest, PlayerResponse
from ...utils import estimate_holding_strength
from .._decision_compat import LegacyDecisionAdapter

__all__ = ["HeroCallerBot"]


class HeroCallerBot(LegacyDecisionAdapter, Player):
    """A bot that calls big bets to 'keep opponents honest,' often incorrectly.

    Uses hand strength evaluation but makes poor calling decisions. Overestimates
    bluff frequency and calls large bets with marginal hands even when equity suggests
    folding would be better.

    - **Key Traits:** Calls large bets with marginal hands, suspicious of bluffs,
      misuses hand strength data to justify calls.
    - **Strengths:** Occasionally catches bluffs, uses hand evaluation.
    - **Weaknesses:** Loses chips to value bets, poor risk/reward decisions despite equity info.
    - **Common At:** All stakes, recreational players.
    """

    cls_uid = "04c4fb16c2d043d9881ee4a42b534809"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Call large bets to catch bluffs, even with marginal holdings and weak equity."""
        game = request.game
        valid_actions = request.valid_actions
        min_raise_amount = request.min_raise_amount
        call_amount = request.call_amount
        min_bet_amount = request.min_bet_amount
        snapshot = game.get_player_snapshot(self.uid)
        # Evaluate hand strength
        private_cards = snapshot.state.holding.cards
        community_cards = game.state.community_cards

        # Get hand equity but overvalue it
        if community_cards:
            hand_equity = estimate_holding_strength(
                private_cards,
                community_cards=community_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=300,
                n_players=len(game.state.get_players_in_hand()),
            )
        else:
            # Pre-flop estimation
            hand_equity = estimate_holding_strength(
                private_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=150,
                n_players=len(game.state.get_players_in_hand()),
            )

        # Hero caller overestimates hand strength
        marginal_hand = hand_equity > 0.20  # Calls with very weak hands

        # Will call even large bets with marginal equity (signature move)
        if ActionType.CALL in valid_actions and marginal_hand:
            # Hero caller calls even big bets (often incorrectly)
            if call_amount <= request.max_amount * 0.6:
                return PlayerResponse.call()

        # Check when possible
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        # Will bet sometimes but not aggressively
        if ActionType.BET in valid_actions:
            bet_amount = min(min_bet_amount * 2, request.max_amount)
            return PlayerResponse.bet(bet_amount)

        # Rarely raises
        if ActionType.RAISE in valid_actions:
            raise_amount = min(min_raise_amount, request.max_amount)
            return PlayerResponse.raise_by(raise_amount)

        # Folds only when forced to
        return PlayerResponse.fold()
