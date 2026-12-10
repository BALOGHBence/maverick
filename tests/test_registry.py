import unittest

import maverick.players
from maverick import Player
from maverick.utils import get_builtin_players


class TestGetBuiltinPlayers(unittest.TestCase):
    """Tests for maverick.utils.get_builtin_players."""

    def test_returns_all_builtin_players(self) -> None:
        expected = {
            name: getattr(maverick.players, name) for name in maverick.players.__all__
        }
        self.assertEqual(get_builtin_players(), expected)

    def test_sorted_by_name(self) -> None:
        names = list(get_builtin_players())
        self.assertEqual(names, sorted(names))

    def test_excludes_abstract_base_class(self) -> None:
        self.assertNotIn("Player", get_builtin_players())

    def test_excludes_players_defined_outside_maverick(self) -> None:
        class OutsideBot(Player):
            def decide_action(self, **kwargs):  # pragma: no cover
                raise NotImplementedError

        self.assertNotIn("OutsideBot", get_builtin_players())

    def test_same_named_class_does_not_hide_builtin(self) -> None:
        class CallBot(Player):
            def decide_action(self, **kwargs):  # pragma: no cover
                raise NotImplementedError

        self.assertIs(get_builtin_players()["CallBot"], maverick.players.CallBot)


if __name__ == "__main__":
    unittest.main()
