"""Tests for GameTranscriber."""

import unittest

from maverick import Game, GameEventType, ActionType, Player, PlayerAction, PlayerState
from maverick.listeners.game_transcriber import GameTranscriber


class MockPlayer(Player):
    def __init__(self, actions=None, **kwargs):
        super().__init__(**kwargs)
        self._actions = actions or []
        self._action_index = 0

    def decide_action(self, *, game, valid_actions, min_raise_amount, call_amount, min_bet_amount) -> PlayerAction:
        if self._action_index < len(self._actions):
            action_type, amount = self._actions[self._action_index]
            self._action_index += 1
            return PlayerAction(player_uid=self.uid, action_type=action_type, amount=amount or 0)
        return PlayerAction(player_uid=self.uid, action_type=ActionType.FOLD)


def _make_game(max_hands=1, p1_actions=None, p2_actions=None):
    game = Game(small_blind=10, big_blind=20, max_hands=max_hands, first_button_position=0)
    p1 = MockPlayer(uid="p1", name="Alice", actions=p1_actions or [(ActionType.FOLD, None)])
    p2 = MockPlayer(uid="p2", name="Bob", actions=p2_actions or [(ActionType.FOLD, None)])
    game.add_player(p1, state=PlayerState(stack=500))
    game.add_player(p2, state=PlayerState(stack=500))
    return game, p1, p2


class TestGameTranscriberInit(unittest.TestCase):
    def test_history_empty_before_game_starts(self):
        game, _, _ = _make_game()
        transcriber = GameTranscriber(game)
        self.assertEqual(transcriber.history, "")

    def test_event_dump_empty_before_game_starts(self):
        game, _, _ = _make_game()
        transcriber = GameTranscriber(game)
        self.assertEqual(transcriber.event_dump, [])

    def test_listen_none_does_nothing(self):
        transcriber = GameTranscriber(None)
        self.assertEqual(transcriber.history, "")

    def test_listen_after_construction(self):
        game, _, _ = _make_game()
        transcriber = GameTranscriber()
        transcriber.listen(game)
        game.start()
        self.assertGreater(len(transcriber.history), 0)


class TestGameTranscriberHistory(unittest.TestCase):
    def setUp(self):
        self.game, self.p1, self.p2 = _make_game()
        self.transcriber = GameTranscriber(self.game)
        self.game.start()

    def test_history_is_non_empty_after_game(self):
        self.assertGreater(len(self.transcriber.history), 0)

    def test_history_is_string(self):
        self.assertIsInstance(self.transcriber.history, str)

    def test_history_contains_game_started(self):
        self.assertIn("Game Started", self.transcriber.history)

    def test_history_contains_player_names(self):
        self.assertIn("Alice", self.transcriber.history)
        self.assertIn("Bob", self.transcriber.history)

    def test_history_contains_blind_info(self):
        self.assertIn("Small blind: 10", self.transcriber.history)
        self.assertIn("Big blind: 20", self.transcriber.history)

    def test_history_contains_hand_section(self):
        self.assertIn("Hand 1", self.transcriber.history)

    def test_history_contains_button_info(self):
        self.assertIn("is on the button", self.transcriber.history)

    def test_history_contains_blind_positions(self):
        self.assertIn("is the small blind", self.transcriber.history)
        self.assertIn("is the big blind", self.transcriber.history)

    def test_history_contains_fold_action(self):
        self.assertIn("folds", self.transcriber.history)


class TestGameTranscriberEventDump(unittest.TestCase):
    def setUp(self):
        self.game, _, _ = _make_game()
        self.transcriber = GameTranscriber(self.game)
        self.game.start()

    def test_event_dump_non_empty_after_game(self):
        self.assertGreater(len(self.transcriber.event_dump), 0)

    def test_event_dump_entries_are_dicts(self):
        for entry in self.transcriber.event_dump:
            self.assertIsInstance(entry, dict)

    def test_event_dump_entries_have_uid_and_ts(self):
        for entry in self.transcriber.event_dump:
            self.assertIn("uid", entry)
            self.assertIn("ts", entry)


class TestGameTranscriberActions(unittest.TestCase):
    def _run(self, p1_actions, p2_actions):
        game, _, _ = _make_game(p1_actions=p1_actions, p2_actions=p2_actions)
        transcriber = GameTranscriber(game)
        game.start()
        return transcriber.history

    def test_call_action_logged(self):
        history = self._run(
            p1_actions=[(ActionType.CALL, None), (ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None)],
            p2_actions=[(ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None)],
        )
        self.assertIn("calls", history)

    def test_check_action_logged(self):
        history = self._run(
            p1_actions=[(ActionType.CALL, None), (ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None)],
            p2_actions=[(ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None)],
        )
        self.assertIn("checks", history)

    def test_raise_action_logged(self):
        history = self._run(
            p1_actions=[(ActionType.RAISE, 40), (ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None)],
            p2_actions=[(ActionType.CALL, None), (ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None)],
        )
        self.assertIn("raises", history)

    def test_pot_won_logged(self):
        history = self._run(
            p1_actions=[(ActionType.FOLD, None)],
            p2_actions=[],
        )
        self.assertIn("wins", history)

    def test_showdown_logged(self):
        history = self._run(
            p1_actions=[(ActionType.CALL, None), (ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None)],
            p2_actions=[(ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None), (ActionType.CHECK, None)],
        )
        self.assertIn("SHOWDOWN", history)

    def test_bet_action_logged(self):
        # Heads-up: Alice (button, small blind) calls and Bob checks pre-flop.
        # Bob acts first on the flop and bets 40 into a pot of 40.
        history = self._run(
            p1_actions=[(ActionType.CALL, None), (ActionType.FOLD, None)],
            p2_actions=[(ActionType.CHECK, None), (ActionType.BET, 40)],
        )
        self.assertIn("[Bob] bets 40. Remaining stack: 440.", history)

    def test_all_in_action_logged(self):
        # Alice posts the small blind (10) and then shoves the rest of her
        # 500 chips, so her total bet on the street is 500.
        history = self._run(
            p1_actions=[(ActionType.ALL_IN, None)],
            p2_actions=[(ActionType.FOLD, None)],
        )
        self.assertIn(
            "[Alice] goes all in for a total bet of 500. Remaining stack: 0.", history
        )


class TestGameTranscriberStacks(unittest.TestCase):
    def test_action_reports_stack_after_the_action(self):
        # Heads-up: Alice is on the button and posts the small blind (10),
        # so after calling the big blind her stack is 500 - 20 = 480.
        game, _, _ = _make_game(
            p1_actions=[(ActionType.CALL, 10)],
            p2_actions=[(ActionType.CHECK, None)],
        )
        transcriber = GameTranscriber(game)
        game.start()
        self.assertIn("[Alice] calls. Remaining stack: 480.", transcriber.history)

    def test_player_added_after_listening_is_transcribed(self):
        game = Game(small_blind=10, big_blind=20, max_hands=1, first_button_position=0)
        transcriber = GameTranscriber(game)
        game.add_player(MockPlayer(uid="p1", name="Alice"), state=PlayerState(stack=500))
        game.add_player(MockPlayer(uid="p2", name="Bob"), state=PlayerState(stack=500))
        game.start()
        self.assertIn("[Alice] folds. Remaining stack: 490.", transcriber.history)


class TestGameTranscriberHoleCards(unittest.TestCase):
    @staticmethod
    def _record_holdings(game):
        """Record each hand's holdings, by player name, when they are dealt."""
        hands = []

        def record(event, game):
            hands.append({p.name: p.state.holding for p in game.state.players})

        game.subscribe(GameEventType.HOLE_CARDS_DEALT, record)
        return hands

    @staticmethod
    def _hole_card_blocks(history):
        """Return the player lines under each "Hole cards:" heading."""
        lines = history.splitlines()
        blocks = []
        for i, line in enumerate(lines):
            if line == "Hole cards:":
                block = []
                for entry in lines[i + 1 :]:
                    if not entry.strip():
                        break
                    block.append(entry)
                blocks.append(block)
        return blocks

    def test_hole_cards_hidden_by_default(self):
        game, _, _ = _make_game()
        transcriber = GameTranscriber(game)
        game.start()
        self.assertFalse(transcriber.show_hole_cards)
        self.assertNotIn("Hole cards:", transcriber.history)

    def test_hole_cards_shown_when_enabled(self):
        game, _, _ = _make_game()
        hands = self._record_holdings(game)
        transcriber = GameTranscriber(game, show_hole_cards=True)
        game.start()

        [block] = self._hole_card_blocks(transcriber.history)
        expected = [
            f"    {name}: {[card.code() for card in holding.cards]}"
            for name, holding in hands[0].items()
        ]
        self.assertEqual(block, expected)

    def test_hole_cards_logged_once_per_hand(self):
        game, _, _ = _make_game(max_hands=3)
        transcriber = GameTranscriber(game, show_hole_cards=True)
        game.start()
        self.assertEqual(len(self._hole_card_blocks(transcriber.history)), 3)

    def test_players_without_cards_are_left_out(self):
        # Alice goes all in and Bob calls. With this seed Bob wins, so Alice is
        # eliminated after the first hand and gets no cards in the next ones.
        game = Game(small_blind=10, big_blind=20, max_hands=3, seed=2)
        game.add_player(
            MockPlayer(uid="p1", name="Alice", actions=[(ActionType.ALL_IN, None)]),
            state=PlayerState(stack=100),
        )
        game.add_player(
            MockPlayer(uid="p2", name="Bob", actions=[(ActionType.CALL, None)]),
            state=PlayerState(stack=100),
        )
        game.add_player(MockPlayer(uid="p3", name="Carol"), state=PlayerState(stack=500))
        hands = self._record_holdings(game)
        transcriber = GameTranscriber(game, show_hole_cards=True)
        game.start()

        blocks = self._hole_card_blocks(transcriber.history)
        self.assertEqual(len(blocks), len(hands))
        self.assertTrue(
            any(None in hand.values() for hand in hands),
            "the scenario should eliminate a player; pick another seed",
        )
        for hand, block in zip(hands, blocks):
            listed = {line.split(":")[0].strip() for line in block}
            dealt = {name for name, holding in hand.items() if holding is not None}
            self.assertEqual(listed, dealt)


class TestGameTranscriberSectionHeaders(unittest.TestCase):
    def test_section_header_fills_max_line_length(self):
        game, _, _ = _make_game()
        transcriber = GameTranscriber(game)
        game.start()
        lines = transcriber.history.splitlines()
        header_lines = [l for l in lines if set(l) <= {"=", "-", " "} and len(l) > 0]
        for line in header_lines:
            self.assertLessEqual(len(line), transcriber.max_line_length)

    def test_multi_hand_contains_multiple_hand_headers(self):
        game = Game(small_blind=10, big_blind=20, max_hands=3, first_button_position=0)
        p1 = MockPlayer(uid="p1", name="Alice")
        p2 = MockPlayer(uid="p2", name="Bob")
        game.add_player(p1, state=PlayerState(stack=500))
        game.add_player(p2, state=PlayerState(stack=500))
        transcriber = GameTranscriber(game)
        game.start()

        self.assertIn("Hand 1", transcriber.history)
        self.assertIn("Hand 2", transcriber.history)
        self.assertIn("Hand 3", transcriber.history)


if __name__ == "__main__":
    unittest.main()
