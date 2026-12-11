import importlib
import inspect
from typing import TYPE_CHECKING

from .._registered_players import registered_players

if TYPE_CHECKING:  # pragma: no cover
    from ..player import Player

__all__ = ["get_builtin_players"]


def _is_maverick_module(module: str) -> bool:
    return module == "maverick" or module.startswith("maverick.")


def get_builtin_players() -> dict[str, type["Player"]]:
    """Return the player classes that ship with Maverick, keyed by class name.

    Every concrete subclass of :class:`~maverick.player.Player` registers itself when
    it is defined. This function reads that registry and keeps only the classes that
    are defined inside the ``maverick`` package, so player classes defined by users,
    in tests or in other packages are left out. Abstract classes, like
    :class:`~maverick.player.Player` itself, are left out too.

    The built-in players are imported first, so the result is complete even if
    :mod:`maverick.players` has not been imported yet.

    .. versionadded:: 0.9.0

    Returns
    -------
    dict[str, type[Player]]
        The built-in, concrete player classes, keyed by class name and sorted by name.

    Example
    -------
    >>> from maverick.utils import get_builtin_players
    >>> players = get_builtin_players()
    >>> players["CallBot"].__name__
    'CallBot'
    """
    # Imported here and not at module level, because the built-in players
    # import maverick.utils themselves.
    importlib.import_module("maverick.players")
    builtins = [
        cls
        for cls in registered_players.values()
        if cls is not None
        and _is_maverick_module(cls.__module__)
        and not inspect.isabstract(cls)
    ]
    return {cls.__name__: cls for cls in sorted(builtins, key=lambda c: c.__name__)}
