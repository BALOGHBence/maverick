.. meta::
   :description: Reference documentation for all public classes, functions and enumerations of the Maverick library.

API Reference
=============

This section provides detailed documentation for all classes and functions
in the Maverick library.

Core Classes
------------

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.game.Game
   maverick.state.GameState
   maverick.protocol.PlayerLike
   maverick.player.Player
   maverick.playerview.PlayerView
   maverick.playerstate.PlayerState
   maverick.playerdecision.PlayerRequest
   maverick.playerdecision.PlayerDecision
   maverick.playerdecision.PlayerResponse
   maverick.playeraction.PlayerAction

Player decision API
-------------------

Players implement ``decide(request)`` and return a ``PlayerResponse``. The request
groups the read-only player view, legal actions and chip limits. ``PlayerDecision``
contains only an action choice and wager amount, while
``PlayerResponse`` adds optional player-private rationale and JSON-compatible payload.
The engine creates ``PlayerAction`` records and sets its identity, decision time and
chips-moved amount. See :doc:`user_guide/player_migration` for migration details.

Card and Deck
-------------

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.card.Card
   maverick.deck.Deck

.. _players_api_reference:

Players
-------

There are two kinds of built-in players. The first kind is simple bots with very simple logic.
The second kind is player archetypes that implement common behavioral patterns of poker players.

Simple Bots
^^^^^^^^^^^

These bots have extremely simple logic and are mainly intended for testing and demonstration purposes.

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.players.AggressiveBot
   maverick.players.CallBot
   maverick.players.FoldBot

Player Archetypes
^^^^^^^^^^^^^^^^^

The following player archetypes implement common behavioral patterns observed in poker players.

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.players.ABCBot
   maverick.players.BullyBot
   maverick.players.FishBot
   maverick.players.GrinderBot
   maverick.players.GTOBot
   maverick.players.HeroCallerBot
   maverick.players.LooseAggressiveBot
   maverick.players.LoosePassiveBot
   maverick.players.ManiacBot
   maverick.players.ScaredMoneyBot
   maverick.players.SharkBot
   maverick.players.TightAggressiveBot
   maverick.players.TightPassiveBot
   maverick.players.TiltedBot
   maverick.players.WhaleBot

Events and Event Handling
-------------------------

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.events.GameEvent
   maverick.eventbus.EventBus

.. _listeners_api_reference:

Listeners
---------
Listeners are classes that can subscribe to game events and perform actions when those events occur. They are useful for collecting data, logging, or implementing custom behavior in response to game events.

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.listeners.GameStateCollector
   maverick.listeners.GameTranscriber

.. _saved_games_api_reference:

Saved Games
-----------

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.replay.Replay
   maverick.savegame.SaveFormatError

.. _rules_api_reference:

Rules
-----

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.rules.PokerRules
   maverick.rules.DealingRules
   maverick.rules.StakesRules
   maverick.rules.ShowdownRules

.. _settings_api_reference:

Settings
--------

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.config.IsolationSettings
   maverick.config.resolve_settings

Hand Evaluation
---------------

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.hand.Hand
   maverick.holding.Holding

Utilities
---------

.. autosummary::
   :toctree: _autosummary
   :recursive:

   maverick.utils.scoring.score_hand
   maverick.utils.holding_strength.estimate_holding_strength
   maverick.utils.registry.get_builtin_players

Enumerations
------------

.. autosummary::
   :toctree: _autosummary

   maverick.enums.Suit
   maverick.enums.Rank
   maverick.enums.Street
   maverick.enums.HandType
   maverick.enums.PlayerStateType
   maverick.enums.GameStage
   maverick.enums.ActionType
   maverick.enums.GameEventType
   maverick.enums.PlayerIsolation
