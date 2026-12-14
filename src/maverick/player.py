import warnings
from abc import ABC, ABCMeta
from typing import TYPE_CHECKING, Any, Optional
import uuid
from weakref import WeakSet

from .enums import ActionType
from .playeraction import PlayerAction
from .playerdecision import PlayerDecision, PlayerRequest, PlayerResponse
from .playerstate import PlayerState
from ._registered_players import registered_players

if TYPE_CHECKING:  # pragma: no cover
    from .events import GameEvent
    from .playerview import PlayerView

__all__ = ["Player"]

# Registry for classes by their cls_uid
_uid_registry: dict[str, type["Player"]] = {}


def _default_decision_method(func: Any) -> Any:
    """Mark one of ``Player``'s own decision methods as not implemented."""
    func._maverick_default_decision = True
    return func


def _is_default(func: Any) -> bool:
    return getattr(func, "_maverick_default_decision", False)


class PlayerMeta(ABCMeta):

    def __init__(self, name, bases, namespace, *args, **kwargs):
        super().__init__(name, bases, namespace, *args, **kwargs)

    def __new__(metaclass, name, bases, namespace, *args, **kwargs):
        cls = super().__new__(metaclass, name, bases, namespace, *args, **kwargs)
        # A player must implement ``decide`` or the deprecated ``decide_action``.
        # Neither is abstract on its own, so a class that implements neither is
        # marked abstract here: it can't be instantiated, like before ``decide``
        # was introduced, and intermediate base classes stay allowed.
        if _is_default(getattr(cls, "decide", None)) and _is_default(
            getattr(cls, "decide_action", None)
        ):
            cls.__abstractmethods__ = cls.__abstractmethods__ | {"decide"}
        if not ABC in bases and getattr(cls, "register", True):
            # Keyed by the fully qualified name, so classes with the same name in
            # different modules don't replace each other.
            registered_players[f"{cls.__module__}.{cls.__qualname__}"] = cls
            # Register by cls_uid only if the class defines one itself. A subclass
            # inherits its parent's cls_uid and must not take the parent's place.
            cls_uid = namespace.get("cls_uid")
            if cls_uid is not None:
                _uid_registry[cls_uid] = cls
        return cls


class Player(metaclass=PlayerMeta):
    """Abstract base class for a poker player."""

    register: bool = True
    cls_uid: Optional[str] = None

    def __init__(
        self,
        *,
        uid: Optional[str] = None,
        name: str,
        **kwargs,
    ):
        _id = kwargs.pop("id", None)
        if _id:
            warnings.warn(
                "Passing id= to Player.__init__ is deprecated, use uid= instead.",
                DeprecationWarning,
                stacklevel=2,
            )
        self.uid = uid or _id or uuid.uuid4().hex
        self.name = name
        self._view: "Optional[PlayerView]" = None

    @property
    def id(self) -> str:
        """Deprecated: use ``uid`` instead."""
        warnings.warn(
            "Player.id is deprecated, use Player.uid instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.uid

    @property
    def game(self) -> Optional["PlayerView"]:
        """The most recent view of the game this player received, or None.

        The engine refreshes this view right before calling :meth:`decide_action` and
        the event hooks, so it is current inside those methods. Outside of them it
        reflects the game as of the player's last decision or event.

        .. versionchanged:: 0.7.0
            Returns a :class:`~maverick.playerview.PlayerView` instead of the live
            :class:`~maverick.game.Game` instance.
        """
        return self._view

    @property
    def state(self) -> Optional["PlayerState"]:
        """The state of the player as of the most recent view of the game."""
        if self._view is None:
            return None
        snapshot = self._view.me
        return snapshot.state if snapshot is not None else None

    @classmethod
    def get_by_uid(cls, uid: str) -> Optional[type["Player"]]:
        """
        Get a player class by its unique identifier.

        Parameters
        ----------
        uid : str
            The unique identifier of the player class.

        Returns
        -------
        Optional[type[Player]]
            The player class with the given uid, or None if not found.

        Notes
        -----
        A class is registered under a uid only if it sets ``cls_uid`` in its own
        body. A subclass that inherits ``cls_uid`` from its parent is not
        registered under the parent's uid.

        .. versionchanged:: 0.9.0
            Subclasses no longer take the place of their parent class.
        """
        return _uid_registry.get(uid)

    @_default_decision_method
    def decide(self, request: PlayerRequest) -> PlayerResponse:
        """Return a response to a decision request."""
        raise NotImplementedError

    @_default_decision_method
    def decide_action(
        self,
        *,
        game: "PlayerView",
        valid_actions: list[ActionType],
        min_raise_amount: int,
        call_amount: int,
        min_bet_amount: int,
    ) -> PlayerAction:
        """
        Decide on an action to take during the player's turn.

        The function should return a valid instance of PlayerAction.

        Parameters
        ----------
        game : PlayerView
            A read-only view of the game from this player's perspective. It contains
            the public game state, the player's own hole cards, the rules and the
            event history, but not the deck or the hole cards of other players.

            .. versionchanged:: 0.7.0
                A :class:`~maverick.playerview.PlayerView` is passed instead of the
                live :class:`~maverick.game.Game` instance.
        valid_actions : list[ActionType]
            List of valid actions the player can take.
        min_raise_amount : int
            Minimum extra chips this player must add right now to complete a minimum raise.
        call_amount : int
            Amount of chips this player must add right now to call the current bet.
        min_bet_amount : int
            Minimum chips this player must add right now to make a bet.

        Returns
        -------
        PlayerAction
            An instance of PlayerAction representing the chosen action.
        """
        ...

    def on_event(
        self, event: "GameEvent", game: "PlayerView"
    ) -> None:  # pragma: no cover
        """
        Optional hook called when a game event occurs.

        This method is called synchronously after global event handlers.
        Exceptions in this method are caught and logged by the engine.

        Parameters
        ----------
        event : GameEvent
            The game event that occurred, with private information removed.
        game : PlayerView
            A read-only view of the game from this player's perspective.

            .. versionchanged:: 0.7.0
                A :class:`~maverick.playerview.PlayerView` is passed instead of the
                live :class:`~maverick.game.Game` instance.

        Notes
        -----
        This is an optional hook. The default implementation does nothing.
        Subclasses can override this method to observe events.
        """
        ...

    def export_state(self) -> Optional[dict[str, Any]]:
        """
        Optional hook that returns the state of the player.

        Together with :meth:`import_state` this forms a pair: ``export_state`` returns
        everything needed to restore the player later, as a JSON-serializable
        ``dict``, and ``import_state`` restores it. Typical contents are statistics
        the player collects while it plays, opponent models, or the cost of calls to
        an external service. Leave out secrets such as API keys and anything that can
        be recreated, such as clients.

        :meth:`Game.get_player_state <maverick.game.Game.get_player_state>` reads it.
        This matters most for players isolated in worker processes: the player object
        there is a copy, so attributes it changes while playing are not visible on the
        object passed to :meth:`Game.add_player <maverick.game.Game.add_player>`. The
        returned data is sent to the engine as JSON, so it is the only way to get data
        out of an isolated player. The engine reads it one last time when the worker
        stops, so it stays available after the game has ended.

        Returns
        -------
        dict | None
            JSON-serializable data, or ``None`` (the default) if the player has no
            state worth keeping.

        .. versionadded:: 0.7.0
        """
        return None

    def import_state(self, state: dict[str, Any]) -> None:
        """
        Optional hook that restores a state returned by :meth:`export_state`.

        :meth:`Game.set_player_state <maverick.game.Game.set_player_state>` calls it.
        For players isolated in worker processes, it runs in the worker, on the copy
        of the player that actually plays.

        Parameters
        ----------
        state : dict
            A copy of data previously returned by :meth:`export_state`, after a round
            trip through JSON.

        .. versionadded:: 0.7.0
        """
        return None


_warned_legacy_classes: WeakSet[type] = WeakSet()


def _uses_legacy_decision(player: Any) -> bool:
    for cls in type(player).__mro__:
        decide = cls.__dict__.get("decide")
        legacy = cls.__dict__.get("decide_action")
        if callable(decide) and decide is not Player.decide:
            return False
        if callable(legacy) and legacy is not Player.decide_action:
            return True
    return not callable(getattr(player, "decide", None))


def warn_legacy_player(player: Any) -> None:
    """Warn once per class when the legacy interface is selected."""
    cls = type(player)
    if _uses_legacy_decision(player) and cls not in _warned_legacy_classes:
        warnings.warn(
            f"{cls.__name__}.decide_action is deprecated and will be removed in 1.0.0; implement decide instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        _warned_legacy_classes.add(cls)


class InvalidPlayerResponse(TypeError):
    """A player returned something that is not a valid decision.

    The engine folds the player's hand. Exceptions raised by the player's own code
    are not wrapped and propagate, as they did before ``decide`` was introduced.
    """


def _to_response(result: Any) -> PlayerResponse:
    """Validate what a player returned."""
    try:
        if not isinstance(result, PlayerResponse):
            raise TypeError(
                f"decide must return a PlayerResponse, got {type(result).__name__}"
            )
        # Validate again: a response built with model_construct, or changed
        # after it was created, skips validation.
        return PlayerResponse.model_validate(result.model_dump())
    except (TypeError, ValueError) as exc:
        raise InvalidPlayerResponse(str(exc)) from exc


def invoke_player_decision(
    player: Any, request: PlayerRequest, *, warn_legacy: bool = True
) -> PlayerResponse:
    """Call the player's decision method and return a validated response.

    Players that only implement the deprecated ``decide_action`` are called with
    the old keyword arguments, and a returned ``PlayerAction`` is converted.

    Raises
    ------
    InvalidPlayerResponse
        If the player returned something that is not a valid response.
    """
    if not _uses_legacy_decision(player):
        return _to_response(player.decide(request))
    if warn_legacy:
        warn_legacy_player(player)
    me = request.game.me
    legacy_call_amount = (
        request.game.state.current_bet - me.state.current_bet
        if me is not None
        else request.call_amount
    )
    result = player.decide_action(
        game=request.game,
        valid_actions=list(request.valid_actions),
        min_raise_amount=request.min_raise_amount,
        call_amount=legacy_call_amount,
        min_bet_amount=request.min_bet_amount,
    )
    if not isinstance(result, PlayerAction):
        raise InvalidPlayerResponse(
            f"decide_action must return a PlayerAction, got {type(result).__name__}"
        )
    try:
        # The engine sets player_uid and decision_time_seconds itself.
        response = PlayerResponse(
            decision=PlayerDecision(
                action_type=result.action_type, amount=result.amount
            ),
            rationale=result.rationale,
            payload=result.payload,
        )
    except ValueError as exc:
        raise InvalidPlayerResponse(str(exc)) from exc
    return _to_response(response)
