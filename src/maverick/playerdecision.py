"""Models for a player's decision request and response."""

from typing import Any, Optional, Self

from pydantic import (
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


class PlayerRequest(BaseModel):
    """Information available to a player for a single decision."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    game: PlayerView
    valid_actions: tuple[ActionType, ...]
    call_amount: int
    min_bet_amount: int
    min_raise_amount: int
    max_amount: int

    def can(self, action_type: ActionType) -> bool:
        return action_type in self.valid_actions


class PlayerDecision(BaseModel):
    """The player's choice, without engine-owned metadata."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    action_type: ActionType
    amount: Optional[int] = Field(default=None, ge=0)

    @model_validator(mode="before")
    @classmethod
    def _normalize_amount(cls, data: Any) -> Any:
        if isinstance(data, dict):
            data = dict(data)
            try:
                action_type = ActionType(data.get("action_type"))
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
        return cls(action_type=ActionType.FOLD)

    @classmethod
    def check(cls) -> "PlayerDecision":
        return cls(action_type=ActionType.CHECK)

    @classmethod
    def call(cls) -> "PlayerDecision":
        return cls(action_type=ActionType.CALL)

    @classmethod
    def bet(cls, amount: int) -> "PlayerDecision":
        return cls(action_type=ActionType.BET, amount=amount)

    @classmethod
    def raise_by(cls, amount: int) -> "PlayerDecision":
        return cls(action_type=ActionType.RAISE, amount=amount)

    @classmethod
    def all_in(cls) -> "PlayerDecision":
        return cls(action_type=ActionType.ALL_IN)


class PlayerResponse(BaseModel):
    """A player's decision and private metadata."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision: PlayerDecision
    rationale: Optional[str] = None
    payload: dict[str, JsonValue] = Field(default_factory=dict)

    _validate_payload = field_validator("payload", mode="before")(validate_json_payload)

    @classmethod
    def fold(
        cls,
        *,
        rationale: Optional[str] = None,
        payload: Optional[dict[str, JsonValue]] = None,
    ) -> "PlayerResponse":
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
        return cls(
            decision=PlayerDecision.all_in(),
            rationale=rationale,
            payload=payload if payload is not None else {},
        )
