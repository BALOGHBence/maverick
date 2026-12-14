"""
Player protocol for Texas Hold'em poker game.

This module defines the protocol that all player implementations must follow
to participate in a Texas Hold'em poker game.
"""

from typing import TYPE_CHECKING, Optional, Protocol, runtime_checkable

if TYPE_CHECKING:  # pragma: no cover
    from .game import Game
    from .events import GameEvent
    from .playerdecision import PlayerRequest, PlayerResponse

__all__ = ["PlayerLike", "EventHandler"]


@runtime_checkable
class EventHandler(Protocol):
    """A protocol defining the signature for event handler callables."""

    def __call__(
        self, event: "GameEvent", game: "Game"
    ) -> None: ...  # pragma: no cover


@runtime_checkable
class PlayerLike(Protocol):
    """
    Protocol defining the interface for a valid player implementation.

    Any class implementing this protocol can participate in a Texas Hold'em game.
    Custom player classes must implement all methods defined in this protocol.
    The engine also accepts the deprecated ``decide_action`` interface until 1.0.

    Attributes
    ----------
    uid : Optional[str]
        Unique identifier for the player. Replaces deprecated ``id``.
    name : Optional[str]
        Display name for the player.
    """

    uid: Optional[str]
    name: Optional[str]

    def decide(self, request: "PlayerRequest") -> "PlayerResponse": ...
