"""Domain model for candidate dispatcher actions.

Framework-independent. Represents the output of
generate_scenarios(conflict, state_snapshot) -> CandidateAction[], and the
input consumed by safety validation and optimization.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ActionType(str, Enum):
    """The category of intervention a candidate action represents."""

    HOLD = "HOLD"
    REROUTE = "REROUTE"
    SPEED_ADJUSTMENT = "SPEED_ADJUSTMENT"
    PLATFORM_CHANGE = "PLATFORM_CHANGE"
    PRIORITY_OVERRIDE = "PRIORITY_OVERRIDE"
    CANCEL_STOP = "CANCEL_STOP"


class CandidateAction(BaseModel):
    """A single proposed intervention to resolve or mitigate a conflict."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    conflict_id: str = Field(..., min_length=1)
    train_id: str = Field(..., min_length=1)
    action_type: ActionType
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="Action-specific parameters, e.g. {'hold_minutes': 5}",
    )
    generated_at: datetime = Field(..., description="Timestamp the candidate action was generated")
    estimated_delay_minutes: Optional[float] = Field(default=None, ge=0)
    description: Optional[str] = Field(default=None, max_length=500)

    @field_validator("generated_at")
    @classmethod
    def require_timezone(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("generated_at must be timezone-aware")
        return v
