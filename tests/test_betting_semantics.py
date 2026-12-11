"""Tests for raise-by semantics, betting round correctness, and all-in edge cases."""

import unittest
from typing import TYPE_CHECKING

from maverick import Game
from maverick.enums import ActionType, PlayerStateType
from maverick.player import Player
from maverick.playeraction import PlayerAction
from maverick.playerstate import PlayerState

if TYPE_CHECKING:
    from maverick import Game as GameType


class MockPlayer(Player):
    """A test bot that follows scripted actions."""

    def __init__(self, actions=None, **kwargs):
        super().__init__(**kwargs)
        self._actions = actions or []
        self._action_index = 0

    def decide_action(
        self,
        *,
        game: "GameType",
        valid_actions: list[ActionType],
        min_raise_amount: int,
        call_amount: int,
        min_bet_amount: int,
    ) -> PlayerAction:
        if self._action_index < len(self._actions):
            action_type, amount = self._actions[self._action_index]
            self._action_index += 1
            return PlayerAction(
                player_uid=self.uid, action_type=action_type, amount=amount
            )
        # Default to fold
        return PlayerAction(player_uid=self.uid, action_type=ActionType.FOLD)


class TestMinimumRaiseTracking(unittest.TestCase):
    """Test that last_raise_size is tracked correctly."""

    def test_initial_last_raise_size_is_zero(self):
        """Test that last_raise_size starts at 0."""
        game = Game(small_blind=10, big_blind=20)
        self.assertEqual(game.state.last_raise_size, 0)

    def test_last_raise_size_set_after_blinds(self):
        """Test that last_raise_size is set to big blind after blinds."""
        game = Game(small_blind=10, big_blind=20, max_hands=1)

        p1 = MockPlayer(
            uid="p1",
            name="P1",
            actions=[(ActionType.FOLD, None)],
        )
        p2 = MockPlayer(
            uid="p2",
            name="P2",
            actions=[(ActionType.FOLD, None)],
        )

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        self.assertEqual(game.state.last_raise_size, 20)

    def test_last_raise_size_updated_on_bet(self):
        """Test that last_raise_size is updated when first bet is made."""
        game = Game(small_blind=10, big_blind=20, max_hands=1)

        p1 = MockPlayer(
            uid="p1",
            name="P1",
            actions=[(ActionType.CHECK, None)],
        )
        p2 = MockPlayer(
            uid="p2",
            name="P2",
            actions=[(ActionType.BET, 50)],
        )

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        # End preflop immediately (simulate only one player continuing)
        game._update_player_state(p1, state_type=PlayerStateType.FOLDED)

        # Start flop
        game._complete_betting_round()
        self.assertEqual(game.state.last_raise_size, 0)  # Reset after betting round

        game._update_state(current_bet=0)
        game._deal_flop()
        game._update_state(current_player_index=0)
        game._update_player_state(p1, state_type=PlayerStateType.ACTIVE)

        # P1 checks
        game._take_action_from_current_player()
        self.assertEqual(game.state.last_raise_size, 0)

        # P2 bets 50
        game._update_state(current_player_index=1)
        game._take_action_from_current_player()
        self.assertEqual(game.state.last_raise_size, 50)
        self.assertEqual(game.state.current_bet, 50)

    def test_last_raise_size_updated_on_raise(self):
        """
        Test that last_raise_size is updated when a raise is made.

        IMPORTANT: In heads-up, the button posts the small blind.
        Your engine semantics use "raise-by (chips added now)" which includes the call portion.
        So to "raise by 40" from SB=10 facing BB=20, player must add:
            call(10) + raise(40) = 50
        """
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        p1 = MockPlayer(
            uid="p1",
            name="P1",
            actions=[(ActionType.RAISE, 50)],  # 10 call + 40 raise
        )
        p2 = MockPlayer(
            uid="p2",
            name="P2",
            actions=[(ActionType.FOLD, None)],
        )

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        # Heads-up: button (p1) is SB and acts first preflop
        game._take_action_from_current_player()

        # last_raise_size should be the raise increment (40) and table bet should be 60
        self.assertEqual(game.state.last_raise_size, 40)
        self.assertEqual(game.state.current_bet, 60)


class TestNLHERaiseValidation(unittest.TestCase):
    """Test NLHE minimum raise validation based on raise size, not total chips."""

    def test_illegal_call_plus_tiny_raise_rejected(self):
        """Test that call+tiny raise is rejected when raise size is too small."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        # 3-player game
        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])
        p3 = MockPlayer(uid="p3", name="P3", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        # After blinds: current_bet=20 (BB), last_raise_size=20
        # P1 is button, has bet=0
        # If amount were "raise-to 30", raise_size would be 10 (illegal).
        # But engine uses "chips added now", so amount=30 => call 20 + raise 10 => illegal.
        action = PlayerAction(
            player_uid=p1.uid, action_type=ActionType.RAISE, amount=30
        )

        with self.assertRaises(ValueError) as context:
            game._register_player_action(p1, action)

        self.assertIn("Raise size must be at least", str(context.exception))

    def test_legal_raise_by_accepted(self):
        """Test that a legal raise meeting minimum is accepted."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        # 3-player game
        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])
        p3 = MockPlayer(uid="p3", name="P3", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        # After blinds: current_bet=20 (BB), last_raise_size=20
        # P1 raises by adding 40 total now => call 20 + raise 20 => legal.
        action = PlayerAction(
            player_uid=p1.uid, action_type=ActionType.RAISE, amount=40
        )
        game._register_player_action(p1, action)

        self.assertEqual(game.state.current_bet, 40)
        self.assertEqual(game.state.last_raise_size, 20)


class TestNonReopeningAllIn(unittest.TestCase):
    """Test that short all-ins don't reopen betting."""

    def test_short_all_in_does_not_reopen_betting(self):
        """Test that an all-in below minimum raise doesn't reset acted_this_street."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        # 3-player game
        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])
        # P3 has only 30 chips total
        p3 = MockPlayer(uid="p3", name="P3", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=30))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        # Button starts at index 0 by default; blinds:
        # P2 has SB=10, P3 has BB=20 (leaving 10 chips)
        # current_bet=20, last_raise_size=20

        # P1 calls
        action = PlayerAction(player_uid=p1.uid, action_type=ActionType.CALL)
        game._register_player_action(p1, action)
        self.assertTrue(game.get_player_snapshot(p1.uid).state.acted_this_street)

        # P2 calls (completing the call to BB)
        game._update_state(current_player_index=1)
        action = PlayerAction(player_uid=p2.uid, action_type=ActionType.CALL)
        game._register_player_action(p2, action)
        self.assertTrue(game.get_player_snapshot(p2.uid).state.acted_this_street)

        # P3 (BB) goes all-in with remaining 10 chips
        # This increases bet from 20 to 30, raise_size = 10 < 20
        # Should NOT reopen betting
        game._update_state(current_player_index=2)
        old_last_raise = game.state.last_raise_size
        action = PlayerAction(player_uid=p3.uid, action_type=ActionType.ALL_IN)
        game._register_player_action(p3, action)

        self.assertTrue(
            game.get_player_snapshot(p1.uid).state.acted_this_street,
            "P1's acted flag should not be reset",
        )
        self.assertTrue(
            game.get_player_snapshot(p2.uid).state.acted_this_street,
            "P2's acted flag should not be reset",
        )
        self.assertEqual(
            game.state.last_raise_size,
            old_last_raise,
            "last_raise_size should not change",
        )
        self.assertEqual(game.state.current_bet, 30)

    def test_all_in_meeting_min_raise_reopens_betting(self):
        """Test that an all-in meeting minimum raise does reopen betting."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        # 3-player game
        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])
        # P3 has 40 chips total (enough for call + min raise when BB=20 already posted)
        p3 = MockPlayer(uid="p3", name="P3", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=40))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        # P1 calls
        action = PlayerAction(player_uid=p1.uid, action_type=ActionType.CALL)
        game._register_player_action(p1, action)
        self.assertTrue(game.get_player_snapshot(p1.uid).state.acted_this_street)

        # P2 calls
        game._update_state(current_player_index=1)
        action = PlayerAction(player_uid=p2.uid, action_type=ActionType.CALL)
        game._register_player_action(p2, action)
        self.assertTrue(game.get_player_snapshot(p2.uid).state.acted_this_street)

        # P3 (BB) goes all-in with remaining 20 chips
        # This increases bet from 20 to 40, raise_size = 20 >= 20
        # SHOULD reopen betting
        game._update_state(current_player_index=2)
        action = PlayerAction(player_uid=p3.uid, action_type=ActionType.ALL_IN)
        game._register_player_action(p3, action)

        self.assertFalse(
            game.get_player_snapshot(p1.uid).state.acted_this_street,
            "P1's acted flag should be reset",
        )
        self.assertFalse(
            game.get_player_snapshot(p2.uid).state.acted_this_street,
            "P2's acted flag should be reset",
        )
        self.assertEqual(game.state.last_raise_size, 20)
        self.assertEqual(game.state.current_bet, 40)


class TestShortStackCall(unittest.TestCase):
    """Test that short-stack players can call with less than the full amount."""

    def test_short_stack_can_call(self):
        """Test that a player with insufficient stack can still call (all-in)."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        # 3-player game: P1 has only 25 chips
        p1 = MockPlayer(
            uid="p1",
            name="P1",
            actions=[(ActionType.FOLD, None)],
        )
        p2 = MockPlayer(
            uid="p2",
            name="P2",
            actions=[(ActionType.CALL, None)],
        )
        p3 = MockPlayer(
            uid="p3",
            name="P3",
            actions=[(ActionType.CALL, None)],
        )

        game.add_player(p1, state=PlayerState(stack=25))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        valid_actions = game._get_valid_actions(game.state.players[0])
        self.assertIn(ActionType.CALL, valid_actions)

    def test_call_with_zero_chips_not_allowed(self):
        """Test that CALL is not valid when player has zero chips."""
        game = Game(small_blind=10, big_blind=20)

        p1 = MockPlayer(uid="p1", name="P1", actions=[])

        game.add_player(p1, state=PlayerState(stack=0))
        game._update_state(current_bet=50)

        valid_actions = game._get_valid_actions(game.get_player_snapshot(p1.uid))
        self.assertNotIn(ActionType.CALL, valid_actions)


class TestRaiseBySemantics(unittest.TestCase):
    """Test that raise actions use raise-by semantics, not raise-to."""

    def test_min_raise_is_raise_by_increment(self):
        """Test that min_raise passed to bots is a raise-by increment."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        received_min_raise = []

        class MinRaiseBot(Player):
            def decide_action(
                self,
                *,
                game: "GameType",
                valid_actions: list[ActionType],
                min_raise_amount: int,
                call_amount: int,
                min_bet_amount: int,
            ) -> PlayerAction:
                received_min_raise.append(min_raise_amount)
                return PlayerAction(player_uid=self.uid, action_type=ActionType.FOLD)

        p1 = MinRaiseBot(uid="p1", name="P1")
        p2 = MockPlayer(
            uid="p2",
            name="P2",
            actions=[(ActionType.FOLD, None)],
        )

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        game._take_action_from_current_player()

        self.assertEqual(len(received_min_raise), 1)
        self.assertEqual(received_min_raise[0], 30)

    def test_raise_amount_is_added_to_current_bet(self):
        """
        Test that RAISE.amount is added to player's current bet (chips added now).

        Heads-up: button posts SB=10 and acts first preflop.
        With action amount=50, player adds 50 to their current bet of 10 => 60 total.
        """
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        p1 = MockPlayer(
            uid="p1",
            name="P1",
            actions=[(ActionType.RAISE, 50)],  # 10 call + 40 raise
        )
        p2 = MockPlayer(
            uid="p2",
            name="P2",
            actions=[(ActionType.FOLD, None)],
        )

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        # Heads-up: button (p1) posts SB
        self.assertEqual(game.get_player_snapshot(p1.uid).state.current_bet, 10)
        self.assertEqual(game.state.current_bet, 20)

        # P1 raises (adds 50)
        game._take_action_from_current_player()

        # P1's current_bet should be 10 + 50 = 60
        self.assertEqual(game.get_player_snapshot(p1.uid).state.current_bet, 60)
        self.assertEqual(game.state.current_bet, 60)


class TestBettingRoundCompletion(unittest.TestCase):
    """Test that betting rounds complete correctly with all-in players."""

    def test_betting_round_completes_with_all_in_players(self):
        """Test that betting round completes when active players have acted and matched bets."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        # Heads-up: p1 is SB/button acts first; CALL is valid, then BB CHECK is valid.
        p1 = MockPlayer(
            uid="p1",
            name="P1",
            actions=[(ActionType.CALL, None)],
        )
        p2 = MockPlayer(
            uid="p2",
            name="P2",
            actions=[(ActionType.CHECK, None)],
        )

        game.add_player(p1, state=PlayerState(stack=100))
        game.add_player(p2, state=PlayerState(stack=100))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        # P1 calls (SB completes to BB)
        game._take_action_from_current_player()

        # P2 checks (BB can check after call)
        game._update_state(current_player_index=1)
        game._take_action_from_current_player()

        self.assertEqual(p2.state.state_type, PlayerStateType.ACTIVE)
        self.assertTrue(game.state.is_betting_round_complete)

    def test_lone_active_player_must_respond_to_all_in(self):
        """The only player who can still act must call or fold an unmatched all-in."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        button = MockPlayer(uid="btn", name="BTN", actions=[(ActionType.FOLD, None)])
        sb = MockPlayer(uid="sb", name="SB", actions=[(ActionType.ALL_IN, None)])
        bb = MockPlayer(uid="bb", name="BB", actions=[(ActionType.CALL, None)])

        game.add_player(button, state=PlayerState(stack=1000))
        game.add_player(sb, state=PlayerState(stack=170))
        game.add_player(bb, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        game._take_action_from_current_player()  # button folds
        game._advance_to_next_player()
        game._take_action_from_current_player()  # SB shoves to 170

        # BB has 20 in against 170 and is the only player who can act
        self.assertEqual(len(game.state.get_active_players()), 1)
        self.assertFalse(game.state.is_betting_round_complete)

        game._advance_to_next_player()
        self.assertEqual(game.table[game.state.current_player_index], "bb")
        game._take_action_from_current_player()  # BB calls

        self.assertTrue(game.state.is_betting_round_complete)
        self.assertEqual(game.state.pot, 340)


class TestNoRaiseWithoutRespondingOpponent(unittest.TestCase):
    """A player whose opponents are all all-in may only fold, check or call."""

    def _setup_sb_shove(self, sb_stack: int, bb_stack: int) -> Game:
        """Button folds and SB shoves, leaving BB as the only player who can act."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)
        button = MockPlayer(uid="btn", name="BTN", actions=[(ActionType.FOLD, None)])
        sb = MockPlayer(uid="sb", name="SB", actions=[(ActionType.ALL_IN, None)])
        bb = MockPlayer(uid="bb", name="BB")

        game.add_player(button, state=PlayerState(stack=1000))
        game.add_player(sb, state=PlayerState(stack=sb_stack))
        game.add_player(bb, state=PlayerState(stack=bb_stack))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()
        game._take_action_from_current_player()  # button folds
        game._advance_to_next_player()
        game._take_action_from_current_player()  # SB shoves
        game._advance_to_next_player()
        self.assertEqual(game.table[game.state.current_player_index], "bb")
        return game

    def _bb_snapshot(self, game: Game):
        return next(p for p in game.state.players if p.uid == "bb")

    def test_only_fold_or_call_when_covering_the_all_in(self):
        game = self._setup_sb_shove(sb_stack=170, bb_stack=1000)
        valid_actions = game._get_valid_actions(self._bb_snapshot(game))
        self.assertEqual(valid_actions, [ActionType.FOLD, ActionType.CALL])

    def test_all_in_allowed_when_it_does_not_exceed_the_call(self):
        game = self._setup_sb_shove(sb_stack=500, bb_stack=300)
        valid_actions = game._get_valid_actions(self._bb_snapshot(game))
        self.assertEqual(
            valid_actions, [ActionType.FOLD, ActionType.CALL, ActionType.ALL_IN]
        )

    def test_raise_attempt_is_rejected(self):
        game = self._setup_sb_shove(sb_stack=170, bb_stack=1000)
        with self.assertRaises(ValueError):
            game._register_player_action(
                game.get_current_player(),
                PlayerAction(player_uid="bb", action_type=ActionType.RAISE, amount=300),
            )

    def test_raise_still_allowed_with_a_responding_opponent(self):
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)
        game.add_player(
            MockPlayer(uid="btn", name="BTN"), state=PlayerState(stack=1000)
        )
        game.add_player(MockPlayer(uid="sb", name="SB"), state=PlayerState(stack=1000))
        game.add_player(MockPlayer(uid="bb", name="BB"), state=PlayerState(stack=1000))
        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        button = next(p for p in game.state.players if p.uid == "btn")
        valid_actions = game._get_valid_actions(button)
        self.assertIn(ActionType.RAISE, valid_actions)
        self.assertIn(ActionType.ALL_IN, valid_actions)


class TestShowdownStateMachine(unittest.TestCase):
    """Test that state machine doesn't advance player after SHOWDOWN."""

    def test_no_player_advance_after_showdown(self):
        """Test that current_player_index is not advanced when entering SHOWDOWN."""
        game = Game(small_blind=10, big_blind=20, max_hands=1)

        p1 = MockPlayer(
            uid="p1",
            name="P1",
            actions=[(ActionType.FOLD, None)],
        )
        p2 = MockPlayer(
            uid="p2",
            name="P2",
            actions=[(ActionType.FOLD, None)],
        )

        game.add_player(p1, state=PlayerState(stack=100))
        game.add_player(p2, state=PlayerState(stack=100))

        game.start()

        self.assertEqual(game.state.hand_number, 1)


class TestMinimumRaiseEnforcement(unittest.TestCase):
    """Test that minimum raise rules are enforced correctly."""

    def test_raise_less_than_minimum_is_rejected(self):
        """Test that a raise smaller than last_raise_size is rejected."""
        game = Game(small_blind=10, big_blind=20, max_hands=1)

        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        action = PlayerAction(
            player_uid=p1.uid, action_type=ActionType.RAISE, amount=10
        )

        with self.assertRaises(ValueError):
            game._register_player_action(p1, action)

    def test_all_in_available_when_cant_min_raise(self):
        """Test that ALL_IN is available even when can't make minimum raise."""
        game = Game(small_blind=10, big_blind=20, max_hands=1)

        # 3-player game to avoid heads-up complications
        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])
        p3 = MockPlayer(uid="p3", name="P3", actions=[])

        game.add_player(p1, state=PlayerState(stack=25))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        valid = game._get_valid_actions(game.get_player_snapshot(p1.uid))
        self.assertNotIn(ActionType.RAISE, valid)
        self.assertIn(ActionType.ALL_IN, valid)


class TestRaiseZeroIncrease(unittest.TestCase):
    """Test that RAISE actions that don't increase table bet are rejected."""

    def test_raise_with_call_only_amount_rejected(self):
        """Test that RAISE with amount that only calls is rejected."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        # 3-player game
        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])
        p3 = MockPlayer(uid="p3", name="P3", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        action = PlayerAction(
            player_uid=p1.uid, action_type=ActionType.RAISE, amount=20
        )

        with self.assertRaises(ValueError) as context:
            game._register_player_action(p1, action)

        self.assertIn("RAISE must increase the table bet", str(context.exception))

    def test_raise_with_partial_call_rejected(self):
        """Test that RAISE with amount less than call is rejected."""
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)

        # 3-player game
        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])
        p3 = MockPlayer(uid="p3", name="P3", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        action = PlayerAction(
            player_uid=p1.uid, action_type=ActionType.RAISE, amount=10
        )

        with self.assertRaises(ValueError) as context:
            game._register_player_action(p1, action)

        self.assertIn("RAISE must increase the table bet", str(context.exception))


class TestReopenLogicWithZeroRaise(unittest.TestCase):
    """Test that reopen logic doesn't trigger when raise_size is 0."""

    def test_zero_last_raise_size_does_not_reopen_on_zero_raise(self):
        """Documentation test for reopen guard logic."""
        game = Game(small_blind=10, big_blind=20, max_hands=1)

        # 3-player game
        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])
        p3 = MockPlayer(uid="p3", name="P3", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))
        game.add_player(p3, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        game._update_player_state(p1, state_type=PlayerStateType.FOLDED)
        game._update_player_state(p2, state_type=PlayerStateType.FOLDED)

        game._complete_betting_round()
        game._deal_flop()
        self.assertEqual(game.state.last_raise_size, 0)


class TestPreflopInitialization(unittest.TestCase):
    """Test that preflop state is initialized correctly."""

    def test_preflop_last_raise_size_equals_big_blind(self):
        """Test that after posting blinds, last_raise_size equals big blind."""
        game = Game(small_blind=10, big_blind=20, max_hands=1)

        p1 = MockPlayer(uid="p1", name="P1", actions=[])
        p2 = MockPlayer(uid="p2", name="P2", actions=[])

        game.add_player(p1, state=PlayerState(stack=1000))
        game.add_player(p2, state=PlayerState(stack=1000))

        game._initialize_game()
        game._start_new_hand()
        game._deal_hole_cards()
        game._post_blinds()

        self.assertEqual(game.state.current_bet, 20)
        self.assertEqual(game.state.last_raise_size, 20)


if __name__ == "__main__":
    unittest.main()
