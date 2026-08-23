"""Domain model for railway stations.

Framework-independent. Represents a station as a node in the railway
graph. Consumed by the graph, state_manager, simulation, and API layers.
"""
from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StationType(str, Enum):
    """Classification of a station's operational role."""

    TERMINAL = "TERMINAL"
    JUNCTION = "JUNCTION"
    HALT = "HALT"
    YARD = "YARD"
    PASSING_LOOP = "PASSING_LOOP"


class GeoLocation(BaseModel):
    """A geographic coordinate pair."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class Station(BaseModel):
    """A railway station acting as a node in the railway graph."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, description="Unique station identifier")
    name: str = Field(..., min_length=1)
    code: str = Field(..., min_length=1, max_length=10, description="Short timetable/station code")
    station_type: StationType = StationType.HALT
    platform_count: int = Field(default=1, ge=1, le=64)
    location: Optional[GeoLocation] = None
    is_active: bool = Field(default=True, description="Whether the station is currently operational")

    @field_validator("code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        v = v.strip().upper()
        if not v:
            raise ValueError("code must not be blank")
        return v

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be blank")
        return v
