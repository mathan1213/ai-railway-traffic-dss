"""Domain model for trains operating on the railway network.

Framework-independent. Consumed by state_manager, simulation,
conflict_detection, prediction, whatif, and the API layer.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TrainType(str, Enum):
    """Classification of a train service."""

    PASSENGER = "PASSENGER"
    EXPRESS = "EXPRESS"
    FREIGHT = "FREIGHT"
    MAINTENANCE = "MAINTENANCE"
    EMPTY_STOCK = "EMPTY_STOCK"


class TrainStatus(str, Enum):
    """Current operational status of a train."""

    SCHEDULED = "SCHEDULED"
    RUNNING = "RUNNING"
    DELAYED = "DELAYED"
    STOPPED = "STOPPED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"


class TrainPosition(BaseModel):
    """Location of a train expressed relative to a track segment."""

    model_config = ConfigDict(extra="forbid")

    track_id: str = Field(..., min_length=1)
    offset_km: float = Field(..., ge=0, description="Distance in km from the track's from_station_id")


class Train(BaseModel):
    """A train service operating on the railway network."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    identifier: str = Field(..., min_length=1, description="Public-facing train number/headcode")
    train_type: TrainType
    status: TrainStatus = TrainStatus.SCHEDULED
    priority: int = Field(default=5, ge=1, le=10, description="1 = highest priority, 10 = lowest")
    max_speed_kph: float = Field(..., gt=0, le=500)
    current_speed_kph: float = Field(default=0.0, ge=0)
    position: Optional[TrainPosition] = None
    scheduled_departure: Optional[datetime] = None
    scheduled_arrival: Optional[datetime] = None

    @field_validator("scheduled_departure", "scheduled_arrival")
    @classmethod
    def require_timezone(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is not None and v.tzinfo is None:
            raise ValueError("datetime fields must be timezone-aware")
        return v

    @model_validator(mode="after")
    def check_speed_bounds(self) -> "Train":
        if self.current_speed_kph > self.max_speed_kph:
            raise ValueError("current_speed_kph cannot exceed max_speed_kph")
        return self
