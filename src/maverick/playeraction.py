import math
import warnings
from typing import Any, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    field_validator,
    model_validator,
)
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import core_schema

from .enums import ActionType

__all__ = ["PlayerAction"]


class ClosedDict(dict):
    """A dict subtype whose JSON schema includes additionalProperties: false."""

    @classmethod
    def __get_pydantic_core_schema__(cls, source, handler):
        return core_schema.dict_schema()

    @classmethod
    def __get_pydantic_json_schema__(cls, schema, handler) -> JsonSchemaValue:
        return {"type": "object", "properties": {}, "additionalProperties": False}


def validate_json_payload(value: Any) -> Any:
    """Reject values that JSON encoding would silently coerce."""

    def valid(item: Any) -> bool:
        if item is None or type(item) in (str, bool, int):
            return True
        if type(item) is float:
            return math.isfinite(item)
        if isinstance(item, dict):
            return all(type(key) is str and valid(child) for key, child in item.items())
        if type(item) is list:
            return all(valid(child) for child in item)
        return False

    if not isinstance(value, dict) or not valid(value):
        raise ValueError("payload must contain only JSON values")
    return value


class PlayerAction(BaseModel):
    """Represents an action taken by a player during their turn in a game.

    Fields
    ------
    player_uid : str
        Unique identifier of the player taking the action. Replaces deprecated ``player_id``.
    action_type : ActionType
        Type of action being taken.
    amount : Optional[int]
        Chips moved from the stack to the pot; None in older records.
    rationale : Optional[str]
        Private human-readable explanation of the decision.
    payload : dict[str, JsonValue]
        Additional action-specific data passed as a dictionary. This can be used to include
        any extra information needed for the action that isn't covered by the standard fields.

        .. versionadded:: 0.6.0
    decision_time_seconds : Optional[float]
        Time in seconds it took the player to make the decision.
        Automatically populated by the game engine when the action is taken.

        .. versionadded:: 0.6.0
    """

    model_config = ConfigDict(populate_by_name=True, frozen=True)

    player_uid: str = Field(
        ...,
        alias="player_id",
        description="Unique identifier of the player taking the action.",
    )
    action_type: ActionType = Field(..., description="Type of action being taken.")
    amount: Optional[int] = Field(
        default=None,
        ge=0,
        description=(
            "Chips moved from the player's stack into the pot, or None in older records."
        ),
    )

    rationale: Optional[str] = None
    payload: dict[str, JsonValue] = Field(default_factory=dict)
    decision_time_seconds: Optional[float] = Field(
        default=None,
        description="Time in seconds it took the player to make the decision.",
    )

    _validate_payload = field_validator("payload", mode="before")(validate_json_payload)

    @model_validator(mode="before")
    @classmethod
    def _warn_on_player_id(cls, data):
        if isinstance(data, dict) and "player_id" in data and "player_uid" not in data:
            warnings.warn(
                "PlayerAction 'player_id' parameter is deprecated, use 'player_uid' instead.",
                DeprecationWarning,
                stacklevel=2,
            )
        return data

    @property
    def player_id(self) -> str:
        """Deprecated: use ``player_uid`` instead."""
        warnings.warn(
            "PlayerAction.player_id is deprecated, use PlayerAction.player_uid instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.player_uid
