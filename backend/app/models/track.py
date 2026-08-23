"""Domain model for railway track segments.

Framework-independent. Represents a directed/bidirectional edge between
two stations in the railway graph. Consumed by the graph, state_manager,
simulation, and conflict_detection modules.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TrackStatus(str, Enum):
    """Current operational status of a track segment."""

    OPERATIONAL = "OPERATIONAL"
    BLOCKED = "BLOCKED"
    MAINTENANCE = "MAINTENANCE"
    DEGRADED = "DEGRADED"


class TrackType(str, Enum):
    """Classification of a track segment."""

    MAINLINE = "MAINLINE"
    SIDING = "SIDING"
    YARD_TRACK = "YARD_TRACK"
    LOOP = "LOOP"


class Track(BaseModel):
    """A track segment connecting two stations (an edge in the railway graph)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    from_station_id: str = Field(..., min_length=1)
    to_station_id: str = Field(..., min_length=1)
    track_type: TrackType = TrackType.MAINLINE
    status: TrackStatus = TrackStatus.OPERATIONAL
    length_km: float = Field(..., gt=0)
    max_speed_kph: float = Field(..., gt=0, le=500)
    bidirectional: bool = Field(default=True)
    track_number: int = Field(default=1, ge=1, description="Parallel track number between the same station pair")

    @model_validator(mode="after")
    def check_endpoints_distinct(self) -> "Track":
        if self.from_station_id == self.to_station_id:
            raise ValueError("from_station_id and to_station_id must differ")
        return self
