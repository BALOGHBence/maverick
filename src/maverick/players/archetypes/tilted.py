from ...player import Player
from ...enums import ActionType
from ...playerdecision import PlayerRequest, PlayerResponse
from ...utils import estimate_holding_strength
from .._decision_compat import LegacyDecisionAdapter

__all__ = ["TiltedBot"]


class TiltedBot(LegacyDecisionAdapter, Player):
    """A bot that is emotionally compromised after losses or bad beats.

    Uses hand strength evaluation but interprets it irrationally. Makes emotionally-
    driven decisions, overvaluing hands and making revenge plays based on poor
    emotional reasoning rather than sound equity calculations.

    - **Key Traits:** Revenge plays, poor decision-making, irrational use of hand strength.
    - **Strengths:** None while tilted.
    - **Weaknesses:** Severe strategic leaks, misuses equity information.
    - **Common At:** All stakes, especially after big pots.
    """

    cls_uid = "f78a8edbc4fc419099e7ac86c4f6f43c"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Make irrational, emotionally-driven decisions using hand strength poorly."""
        game = request.game
        valid_actions = request.valid_actions
        min_raise_amount = request.min_raise_amount
        min_bet_amount = request.min_bet_amount
        snapshot = game.get_player_snapshot(self.uid)
        # Evaluate hand strength but use it irrationally
        private_cards = snapshot.state.holding.cards
        community_cards = game.state.community_cards

        # Get hand equity but overvalue everything on tilt
        if community_cards:
            hand_equity = estimate_holding_strength(
                private_cards,
                community_cards=community_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=100,  # Tilted player doesn't think clearly
                n_players=len(game.state.get_players_in_hand()),
            )
        else:
            hand_equity = estimate_holding_strength(
                private_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=50,
                n_players=len(game.state.get_players_in_hand()),
            )

        # Tilted players overvalue everything - irrational thresholds
        tilted_mindset = hand_equity > 0.20  # Thinks anything is good enough

        # Often goes all-in on tilt, even with marginal equity
        if (
            ActionType.ALL_IN in valid_actions
            and request.max_amount < game.state.pot * 2
            and tilted_mindset
        ):
            return PlayerResponse.all_in()

        # Raise aggressively without much thought
        if ActionType.RAISE in valid_actions:
            # Tilt raises are often oversized
            raise_amount = min(min_raise_amount * 3, request.max_amount)
            return PlayerResponse.raise_by(raise_amount)

        # Bet aggressively
        if ActionType.BET in valid_actions:
            bet_amount = min(min_bet_amount * 4, request.max_amount)
            return PlayerResponse.bet(bet_amount)

        # Call too often (chasing losses)
        if ActionType.CALL in valid_actions:
            return PlayerResponse.call()

        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        return PlayerResponse.fold()
