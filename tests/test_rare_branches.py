"""Deterministic tests for branches that games with random cards only reach sometimes.

Without these, coverage changes from run to run, depending on the cards dealt.
"""

import unittest

from maverick import (
    ActionType,
    Card,
    Game,
    GameStage,
    Holding,
    Player,
    PlayerAction,
    PlayerState,
    PlayerStateType,
    PlayerView,
    Rank,
    Suit,
)
from maverick.players import CallBot
from maverick.utils import estimate_holding_strength

# A royal flush on the board: every player still in the hand ties
ROYAL_FLUSH = [
    Card(suit=Suit.SPADES, rank=rank)
    for rank in (Rank.ACE, Rank.KING, Rank.QUEEN, Rank.JACK, Rank.TEN)
]


def _holding(*cards: tuple[Suit, Rank]) -> Holding:
    return Holding(cards=[Card(suit=suit, rank=rank) for suit, rank in cards])


def _game_after_blinds(stacks: dict[str, int]) -> tuple[Game, dict[str, CallBot]]:
    """A game with the blinds posted: p1 is the button and acts first, p2 posts the
    small blind (10) and p3 the big blind (20)."""
    game = Game(
        small_blind=10,
        big_blind=20,
        max_hands=1,
        first_button_position=0,
        log_events=False,
    )
    players = {uid: CallBot(uid=uid, name=uid) for uid in stacks}
    for uid, stack in stacks.items():
        game.add_player(players[uid], state=PlayerState(stack=stack))
    game._initialize_game()
    game._start_new_hand()
    game._deal_hole_cards()
    game._post_blinds()
    return game, players


class TestRegisterPlayerAction(unittest.TestCase):
    def test_all_in_below_the_current_bet_doesnt_change_it(self):
        game, players = _game_after_blinds({"p1": 15, "p2": 1000, "p3": 1000})
        self.assertEqual(game.get_current_player().uid, "p1")
        pot = game.state.pot

        game._register_player_action(
            players["p1"],
            PlayerAction(player_uid="p1", action_type=ActionType.ALL_IN),
        )

        self.assertEqual(game.state.pot, pot + 15)
        self.assertEqual(game.state.current_bet, 20)
        state = game.get_player_snapshot("p1").state
        self.assertEqual(state.state_type, PlayerStateType.ALL_IN)
        self.assertEqual(state.stack, 0)

    def test_acting_out_of_turn_is_rejected(self):
        game, players = _game_after_blinds({"p1": 1000, "p2": 1000, "p3": 1000})
        self.assertEqual(game.get_current_player().uid, "p1")
        with self.assertRaisesRegex(ValueError, "Not this player's turn"):
            game._register_player_action(
                players["p2"],
                PlayerAction(player_uid="p2", action_type=ActionType.CALL),
            )


class TestSplitPot(unittest.TestCase):
    def test_odd_chip_goes_to_the_first_winner_after_the_button(self):
        game, players = _game_after_blinds({"p1": 1000, "p2": 1000, "p3": 1000})
        # p1 folded after putting in 5, p2 and p3 put in 10 each and tie, so the
        # first segment of 15 chips doesn't split evenly
        contributed = {"p1": 5, "p2": 10, "p3": 10}
        holdings = {
            "p1": _holding((Suit.CLUBS, Rank.FOUR), (Suit.DIAMONDS, Rank.FIVE)),
            "p2": _holding((Suit.HEARTS, Rank.TWO), (Suit.DIAMONDS, Rank.THREE)),
            "p3": _holding((Suit.CLUBS, Rank.TWO), (Suit.HEARTS, Rank.THREE)),
        }
        for uid, amount in contributed.items():
            game._update_player_state(
                players[uid],
                stack=1000 - amount,  # no chips are created or lost
                current_bet=0,
                total_contributed=amount,
                holding=holdings[uid],
                state_type=(
                    PlayerStateType.FOLDED if uid == "p1" else PlayerStateType.ACTIVE
                ),
            )
        game._update_state(
            stage=GameStage.SHOWDOWN,
            community_cards=tuple(ROYAL_FLUSH),
            pot=sum(contributed.values()),
            button_position=0,
        )

        game._handle_showdown()

        stacks = {uid: game.get_player_snapshot(uid).state.stack for uid in players}
        # 15 = 7 + 7 + 1, then 10 = 5 + 5; p2 sits first after the button
        self.assertEqual(stacks, {"p1": 995, "p2": 1003, "p3": 1002})
        self.assertEqual(game.state.pot, 0)


class TestPotSegmentWithoutEligiblePlayers(unittest.TestCase):
    def test_uncalled_layer_of_a_folded_player_is_refunded(self):
        # Regression test for issue #124. The big blind is all-in for 8, less than
        # the small blind, the button calls 8 and the small blind folds. Only the
        # folded small blind paid into the 8-10 layer, so it goes back to them.
        button, small_blind, big_blind = 0, 1, 2

        class Scripted(Player):
            def decide_action(
                self,
                *,
                game: PlayerView,
                valid_actions: list[ActionType],
                min_raise_amount: int,
                call_amount: int,
                min_bet_amount: int,
            ) -> PlayerAction:
                seat = game.me.state.seat
                action = ActionType.FOLD if seat == small_blind else ActionType.CALL
                return PlayerAction(player_uid=self.uid, action_type=action)

        game = Game(
            small_blind=10,
            big_blind=20,
            max_hands=1,
            first_button_position=0,
            seed=1,
            log_events=False,
        )
        stacks = {button: 1000, small_blind: 1000, big_blind: 8}
        for seat in range(3):
            game.add_player(
                Scripted(uid=f"p{seat}", name=f"p{seat}"),
                state=PlayerState(stack=stacks[seat]),
            )

        game.start()

        final = {p.uid: p.state.stack for p in game.state.players}
        self.assertEqual(sum(final.values()), 2008)
        self.assertEqual(final["p1"], 992)  # 10 posted, 2 refunded
        # the button and the big blind share the 16 called chips and the small
        # blind's 8 dead chips
        self.assertEqual(final["p0"] + final["p2"], 1016)
        self.assertEqual(game.state.pot, 0)

    def test_layer_paid_only_by_folded_players_goes_to_the_hand(self):
        game, players = _game_after_blinds(
            {"p1": 1000, "p2": 1000, "p3": 1000, "p4": 1000}
        )
        # p2 and p3 put in 10 each and folded, p1 and p4 put in 5 each and tie:
        # nobody still in the hand paid into the 5-10 layer
        contributed = {"p1": 5, "p2": 10, "p3": 10, "p4": 5}
        holdings = {
            "p1": _holding((Suit.HEARTS, Rank.TWO), (Suit.DIAMONDS, Rank.THREE)),
            "p2": _holding((Suit.CLUBS, Rank.FOUR), (Suit.DIAMONDS, Rank.FIVE)),
            "p3": _holding((Suit.HEARTS, Rank.FOUR), (Suit.CLUBS, Rank.FIVE)),
            "p4": _holding((Suit.CLUBS, Rank.TWO), (Suit.HEARTS, Rank.THREE)),
        }
        folded = {"p2", "p3"}
        for uid, amount in contributed.items():
            game._update_player_state(
                players[uid],
                stack=1000 - amount,  # no chips are created or lost
                current_bet=0,
                total_contributed=amount,
                holding=holdings[uid],
                state_type=(
                    PlayerStateType.FOLDED if uid in folded else PlayerStateType.ACTIVE
                ),
            )
        game._update_state(
            stage=GameStage.SHOWDOWN,
            community_cards=tuple(ROYAL_FLUSH),
            pot=sum(contributed.values()),
            button_position=0,
        )

        game._handle_showdown()

        stacks = {uid: game.get_player_snapshot(uid).state.stack for uid in players}
        # 20 = 10 + 10, then the dead 10 = 5 + 5
        self.assertEqual(stacks, {"p1": 1010, "p2": 990, "p3": 990, "p4": 1010})
        self.assertEqual(game.state.pot, 0)


class TestHoldingStrength(unittest.TestCase):
    def test_complete_board_deals_no_community_cards(self):
        holding = [
            Card(suit=Suit.HEARTS, rank=Rank.TWO),
            Card(suit=Suit.DIAMONDS, rank=Rank.THREE),
        ]
        # with a royal flush on the board, every simulation is a tie, which counts
        # as a win
        strength = estimate_holding_strength(
            holding, community_cards=ROYAL_FLUSH, n_simulations=20, n_players=3
        )
        self.assertEqual(strength, 1.0)


if __name__ == "__main__":
    unittest.main()
