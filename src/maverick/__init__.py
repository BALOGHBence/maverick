from importlib.metadata import metadata

from .card import Card
from .deck import Deck
from .enums import (
    Suit,
    Rank,
    HandType,
    Street,
    PlayerStateType,
    GameStateType,
    GameStage,
    ActionType,
    GameEventType,
    PlayerIsolation,
)
from .player import Player
from .hand import Hand
from .holding import Holding
from .utils.scoring import score_hand
from .game import Game
from .state import GameState
from .protocol import PlayerLike
from .playeraction import PlayerAction
from .playerdecision import PlayerRequest, PlayerDecision, PlayerResponse
from .playerstate import PlayerState, PlayerSnapshot
from .playerview import PlayerView
from .events import GameEvent
from .table import Table
from .replay import Replay
from .savegame import SaveFormatError

__all__ = [
    "Card",
    "Deck",
    "Suit",
    "Rank",
    "HandType",
    "Street",
    "PlayerStateType",
    "Player",
    "Hand",
    "Holding",
    "score_hand",
    "Game",
    "GameState",
    "GameEventType",
    "PlayerIsolation",
    "GameStateType",
    "GameStage",
    "ActionType",
    "PlayerLike",
    "PlayerAction",
    "PlayerRequest",
    "PlayerDecision",
    "PlayerResponse",
    "PlayerState",
    "PlayerSnapshot",
    "PlayerView",
    "GameEvent",
    "Table",
    "Replay",
    "SaveFormatError",
]

__pkg_name__ = "maverick"
__pkg_metadata__ = metadata(__pkg_name__)
__version__ = __pkg_metadata__["version"]
__description__ = __pkg_metadata__["summary"]
del __pkg_metadata__
