"""Models for a player's decision request and response."""

from typing import Annotated, Any, Optional, Self

from pydantic import (
    BeforeValidator,
    PlainSerializer,
    WithJsonSchema,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    field_validator,
    model_validator,
)

from .enums import ActionType
from .playerview import PlayerView
from .playeraction import validate_json_payload

__all__ = ["PlayerRequest", "PlayerDecision", "PlayerResponse"]


def _to_action_type(value: Any) -> Any:
    """Accept an action type by name (``"RAISE"``) or by value (``5``).

    Names are what the JSON schema of :class:`PlayerDecision` offers, and what an
    LLM is most likely to produce. Values are accepted for data in the format used
    before names were introduced. Anything else is left for Pydantic to reject.
    """
    if isinstance(value, str):
        try:
            return ActionType[value.strip().upper()]
        except KeyError:
            return value
    return value


# ``ActionType`` values are integers. In the JSON form of a decision, which is what an
# LLM reads and writes, the action is given by name instead. The value stored in the
# model is still an ``ActionType``, so recorded actions, save games and replays are
# not affected.
_ActionTypeByName = Annotated[
    ActionType,
    BeforeValidator(_to_action_type),
    PlainSerializer(lambda action: action.name, return_type=str, when_used="json"),
    WithJsonSchema(
        {
            "type": "string",
            "enum": [action.name for action in ActionType],
            "description": "The action to take.",
        }
    ),
]


class PlayerRequest(BaseModel):
    """Everything the engine gives a player for a single decision.

    The engine builds a request each time a player has to act and passes it to
    :meth:`~maverick.player.Player.decide`. All amounts are chips the player would
    move from their stack into the pot right now, like
    :attr:`PlayerDecision.amount`.

    Fields
    ------
    game : PlayerView
        A read-only view of the game from this player's perspective.
    valid_actions : tuple[ActionType, ...]
        The actions the player may take.
    call_amount : int
        Chips to add to call the current bet, capped at the player's stack.
    min_bet_amount : int
        Chips to add for a minimum bet.
    min_raise_amount : int
        Chips to add for a minimum raise.
    max_amount : int
        The most chips the player can add, which is their stack.

    .. versionadded:: 0.12.0
    """

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    game: PlayerView = Field(
        ..., description="A read-only view of the game from this player's perspective."
    )
    valid_actions: tuple[ActionType, ...] = Field(
        ..., description="The actions the player may take."
    )
    call_amount: int = Field(
        ...,
        description="Chips to add to call the current bet, capped at the stack.",
    )
    min_bet_amount: int = Field(..., description="Chips to add for a minimum bet.")
    min_raise_amount: int = Field(..., description="Chips to add for a minimum raise.")
    max_amount: int = Field(
        ..., description="The most chips the player can add (their stack)."
    )

    def can(self, action_type: ActionType) -> bool:
        """Return whether ``action_type`` is one of the valid actions."""
        return action_type in self.valid_actions


class PlayerDecision(BaseModel):
    """The action a player chooses, and nothing else.

    It has no identity, timing, rationale or payload fields, so it can be used
    directly as the structured output schema of an LLM.

    For BET and RAISE, ``amount`` is required and must be positive. For the other
    actions the engine works out the chips itself, so ``amount`` is set to
    ``None`` whatever was given. Limits such as the minimum raise are checked by
    the engine, against the request.

    Fields
    ------
    action_type : ActionType
        The action to take.
    amount : Optional[int]
        For BET and RAISE, the chips to move from the stack into the pot. This is
        NOT the total bet after the action. ``None`` for all other actions.

    .. versionadded:: 0.12.0
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    action_type: _ActionTypeByName = Field(..., description="The action to take.")
    amount: Optional[int] = Field(
        default=None,
        ge=0,
        description=(
            "Only for BET and RAISE: the chips to move from your stack into the "
            "pot. This is NOT the total bet after the action. Null for FOLD, "
            "CHECK, CALL and ALL_IN."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _normalize_amount(cls, data: Any) -> Any:
        if isinstance(data, dict):
            data = dict(data)
            try:
                action_type = ActionType(_to_action_type(data.get("action_type")))
            except (TypeError, ValueError):
                return data
            if action_type in (
                ActionType.FOLD,
                ActionType.CHECK,
                ActionType.CALL,
                ActionType.ALL_IN,
            ):
                data["amount"] = None
        return data

    @model_validator(mode="after")
    def _require_amount(self) -> Self:
        if self.action_type in (ActionType.BET, ActionType.RAISE) and (
            self.amount is None or self.amount <= 0
        ):
            raise ValueError("BET and RAISE require a positive amount")
        return self

    @classmethod
    def fold(cls) -> "PlayerDecision":
        """Fold."""
        return cls(action_type=ActionType.FOLD)

    @classmethod
    def check(cls) -> "PlayerDecision":
        """Check."""
        return cls(action_type=ActionType.CHECK)

    @classmethod
    def call(cls) -> "PlayerDecision":
        """Call the current bet."""
        return cls(action_type=ActionType.CALL)

    @classmethod
    def bet(cls, amount: int) -> "PlayerDecision":
        """Bet ``amount`` chips."""
        return cls(action_type=ActionType.BET, amount=amount)

    @classmethod
    def raise_by(cls, amount: int) -> "PlayerDecision":
        """Raise by moving ``amount`` chips from the stack into the pot."""
        return cls(action_type=ActionType.RAISE, amount=amount)

    @classmethod
    def all_in(cls) -> "PlayerDecision":
        """Move the whole stack into the pot."""
        return cls(action_type=ActionType.ALL_IN)


class PlayerResponse(BaseModel):
    """What a player returns from :meth:`~maverick.player.Player.decide`.

    The engine records the response as a :class:`~maverick.playeraction.PlayerAction`.
    The rationale and the payload are private: other players never see them, not
    even after showdown. External event listeners, replays and save games do.

    Fields
    ------
    decision : PlayerDecision
        The chosen action.
    rationale : Optional[str]
        A short, human-readable explanation of the decision.
    payload : dict[str, JsonValue]
        Free-form, machine-readable data, such as token usage or equity estimates.
        It may contain only JSON values.

    .. versionadded:: 0.12.0
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision: PlayerDecision = Field(..., description="The chosen action.")
    rationale: Optional[str] = Field(
        default=None, description="A short explanation of the decision."
    )
    payload: dict[str, JsonValue] = Field(
        default_factory=dict, description="Free-form JSON data."
    )

    _validate_payload = field_validator("payload", mode="before")(validate_json_payload)

    @classmethod
    def fold(
        cls,
        *,
        rationale: Optional[str] = None,
        payload: Optional[dict[str, JsonValue]] = None,
    ) -> "PlayerResponse":
        """Respond with a fold."""
        return cls(
            decision=PlayerDecision.fold(),
            rationale=rationale,
            payload=payload if payload is not None else {},
        )

    @classmethod
    def check(
        cls,
        *,
        rationale: Optional[str] = None,
        payload: Optional[dict[str, JsonValue]] = None,
    ) -> "PlayerResponse":
        """Respond with a check."""
        return cls(
            decision=PlayerDecision.check(),
            rationale=rationale,
            payload=payload if payload is not None else {},
        )

    @classmethod
    def call(
        cls,
        *,
        rationale: Optional[str] = None,
        payload: Optional[dict[str, JsonValue]] = None,
    ) -> "PlayerResponse":
        """Respond with a call."""
        return cls(
            decision=PlayerDecision.call(),
            rationale=rationale,
            payload=payload if payload is not None else {},
        )

    @classmethod
    def bet(
        cls,
        amount: int,
        *,
        rationale: Optional[str] = None,
        payload: Optional[dict[str, JsonValue]] = None,
    ) -> "PlayerResponse":
        """Respond with a bet of ``amount`` chips."""
        return cls(
            decision=PlayerDecision.bet(amount),
            rationale=rationale,
            payload=payload if payload is not None else {},
        )

    @classmethod
    def raise_by(
        cls,
        amount: int,
        *,
        rationale: Optional[str] = None,
        payload: Optional[dict[str, JsonValue]] = None,
    ) -> "PlayerResponse":
        """Respond with a raise that moves ``amount`` chips into the pot."""
        return cls(
            decision=PlayerDecision.raise_by(amount),
            rationale=rationale,
            payload=payload if payload is not None else {},
        )

    @classmethod
    def all_in(
        cls,
        *,
        rationale: Optional[str] = None,
        payload: Optional[dict[str, JsonValue]] = None,
    ) -> "PlayerResponse":
        """Respond with an all-in."""
        return cls(
            decision=PlayerDecision.all_in(),
            rationale=rationale,
            payload=payload if payload is not None else {},
        )
