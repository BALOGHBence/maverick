from ...player import Player
from ...enums import ActionType
from ...playerdecision import PlayerRequest, PlayerResponse
from ...utils import estimate_holding_strength
from .._decision_compat import LegacyDecisionAdapter

__all__ = ["TightAggressiveBot"]


class TightAggressiveBot(LegacyDecisionAdapter, Player):
    """A bot that is selective with starting hands, but bets and raises assertively when involved.

    Uses hand strength evaluation to make disciplined decisions. Only plays hands with
    strong equity and bets aggressively for value when ahead. Uses proper bet sizing
    based on hand strength and pot odds.

    - **Key Traits:** Discipline, strong value betting, positional awareness, uses hand equity.
    - **Strengths:** Consistently profitable, difficult to exploit, makes +EV decisions.
    - **Weaknesses:** Can become predictable if overly rigid.
    - **Common At:** Winning regulars in cash games and tournaments.
    """

    cls_uid = "c358f76838c0417d9ed2a917d2551a6b"

    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Play selectively but aggressively when involved using hand strength."""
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
                n_simulations=800,
                n_players=len(game.state.get_players_in_hand()),
            )
        else:
            # Pre-flop estimation
            hand_equity = estimate_holding_strength(
                private_cards,
                n_private=game.rules.showdown.hole_cards_required,
                n_simulations=300,
                n_players=len(game.state.get_players_in_hand()),
            )

        # TAG thresholds - selective but aggressive
        strong_hand = hand_equity > 0.55
        playable_hand = hand_equity > 0.40

        # Raise aggressively with strong hands
        if ActionType.RAISE in valid_actions and strong_hand:
            # Standard 3x BB or 3x minimum raise, whichever is larger
            # min_raise_amount is the minimum raise-by increment
            raise_by_amount = max(min_raise_amount, game.state.big_blind * 3)
            raise_by_amount = min(raise_by_amount, request.max_amount)
            return PlayerResponse.raise_by(raise_by_amount)

        # Bet for value with strong hands
        if ActionType.BET in valid_actions and strong_hand:
            # Value bet: 2/3 pot or 2-3x BB
            bet_amount = min(
                max(int(game.state.pot * 0.66), min_bet_amount * 2),
                request.max_amount,
            )
            return PlayerResponse.bet(bet_amount)

        # Call selectively with good odds and playable hands
        if ActionType.CALL in valid_actions and playable_hand:
            # TAG calls with proper odds (better than 3:1)
            if (
                call_amount <= request.max_amount
                and game.state.current_bet - snapshot.state.current_bet
                <= request.max_amount
                and call_amount * 3 <= game.state.pot
            ):
                return PlayerResponse.call()

        # Check when free
        if ActionType.CHECK in valid_actions:
            return PlayerResponse.check()

        # Fold without proper odds or weak holding
        return PlayerResponse.fold()
