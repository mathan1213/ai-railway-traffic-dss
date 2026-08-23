"""Domain models for trackside signals and switches (points).

Framework-independent. Consumed by the graph, state_manager,
simulation, and conflict_detection modules.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class SignalAspect(str, Enum):
    """The displayed aspect of a signal, governing train movement authority."""

    RED = "RED"
    YELLOW = "YELLOW"
    GREEN = "GREEN"
    DOUBLE_YELLOW = "DOUBLE_YELLOW"


class SwitchPosition(str, Enum):
    """The physical position of a switch (points)."""

    NORMAL = "NORMAL"
    REVERSE = "REVERSE"


class Signal(BaseModel):
    """A trackside signal controlling train movement authority."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    track_id: str = Field(..., min_length=1)
    position_km: float = Field(..., ge=0, description="Distance along the track from from_station_id")
    aspect: SignalAspect = SignalAspect.RED
    is_automatic: bool = Field(default=True)


class Switch(BaseModel):
    """A track switch (points) enabling routing between tracks."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    track_id: str = Field(..., min_length=1)
    position_km: float = Field(..., ge=0)
    position: SwitchPosition = SwitchPosition.NORMAL
    is_locked: bool = Field(default=False, description="True if the switch is locked and cannot move")
