"""SQLAlchemy persistence models for the Railway Traffic DSS.

Infrastructure/persistence layer. Maps the framework-independent
domain (Pydantic) models in `app.models` to relational tables.

Per CLAUDE.md: `db` is infrastructure and must not be treated as a
linear business-module dependency. Domain models never import
SQLAlchemy; conversion between domain <-> ORM lives here.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.models import (
    ActionType,
    SafetySeverity,
    SignalAspect,
    StationType,
    SwitchPosition,
    TrackStatus,
    TrackType,
    TrainStatus,
    TrainType,
)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class StationORM(Base):
    __tablename__ = "stations"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    code: Mapped[str] = mapped_column(String(10), nullable=False)
    station_type: Mapped[StationType] = mapped_column(
        SAEnum(StationType), nullable=False, default=StationType.HALT
    )
    platform_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class TrackORM(Base):
    __tablename__ = "tracks"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    from_station_id: Mapped[str] = mapped_column(
        String, ForeignKey("stations.id"), nullable=False
    )
    to_station_id: Mapped[str] = mapped_column(
        String, ForeignKey("stations.id"), nullable=False
    )
    track_type: Mapped[TrackType] = mapped_column(
        SAEnum(TrackType), nullable=False, default=TrackType.MAINLINE
    )
    status: Mapped[TrackStatus] = mapped_column(
        SAEnum(TrackStatus), nullable=False, default=TrackStatus.OPERATIONAL
    )
    length_km: Mapped[float] = mapped_column(Float, nullable=False)
    max_speed_kph: Mapped[float] = mapped_column(Float, nullable=False)
    bidirectional: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    track_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    signals: Mapped[list["SignalORM"]] = relationship(
        back_populates="track", cascade="all, delete-orphan"
    )
    switches: Mapped[list["SwitchORM"]] = relationship(
        back_populates="track", cascade="all, delete-orphan"
    )


class SignalORM(Base):
    __tablename__ = "signals"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    track_id: Mapped[str] = mapped_column(String, ForeignKey("tracks.id"), nullable=False)
    position_km: Mapped[float] = mapped_column(Float, nullable=False)
    aspect: Mapped[SignalAspect] = mapped_column(
        SAEnum(SignalAspect), nullable=False, default=SignalAspect.RED
    )
    is_automatic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    track: Mapped["TrackORM"] = relationship(back_populates="signals")


class SwitchORM(Base):
    __tablename__ = "switches"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    track_id: Mapped[str] = mapped_column(String, ForeignKey("tracks.id"), nullable=False)
    position_km: Mapped[float] = mapped_column(Float, nullable=False)
    position: Mapped[SwitchPosition] = mapped_column(
        SAEnum(SwitchPosition), nullable=False, default=SwitchPosition.NORMAL
    )
    is_locked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    track: Mapped["TrackORM"] = relationship(back_populates="switches")


class TrainORM(Base):
    __tablename__ = "trains"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    identifier: Mapped[str] = mapped_column(String, nullable=False)
    train_type: Mapped[TrainType] = mapped_column(SAEnum(TrainType), nullable=False)
    status: Mapped[TrainStatus] = mapped_column(
        SAEnum(TrainStatus), nullable=False, default=TrainStatus.SCHEDULED
    )
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    max_speed_kph: Mapped[float] = mapped_column(Float, nullable=False)
    current_speed_kph: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    position_track_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("tracks.id"), nullable=True
    )
    position_offset_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    scheduled_departure: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scheduled_arrival: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CandidateActionORM(Base):
    __tablename__ = "candidate_actions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    conflict_id: Mapped[str] = mapped_column(String, nullable=False)
    train_id: Mapped[str] = mapped_column(String, ForeignKey("trains.id"), nullable=False)
    action_type: Mapped[ActionType] = mapped_column(SAEnum(ActionType), nullable=False)
    parameters: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    estimated_delay_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    safety_result: Mapped["SafetyValidationResultORM"] = relationship(
        back_populates="candidate_action", uselist=False, cascade="all, delete-orphan"
    )
    recommendations: Mapped[list["RecommendationORM"]] = relationship(
        back_populates="candidate_action", cascade="all, delete-orphan"
    )


class SafetyValidationResultORM(Base):
    __tablename__ = "safety_validation_results"

    candidate_action_id: Mapped[str] = mapped_column(
        String, ForeignKey("candidate_actions.id"), primary_key=True
    )
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    violations: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    validated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    candidate_action: Mapped["CandidateActionORM"] = relationship(
        back_populates="safety_result"
    )


class RecommendationORM(Base):
    __tablename__ = "recommendations"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    candidate_action_id: Mapped[str] = mapped_column(
        String, ForeignKey("candidate_actions.id"), nullable=False
    )
    conflict_id: Mapped[str] = mapped_column(String, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    explanation: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    candidate_action: Mapped["CandidateActionORM"] = relationship(
        back_populates="recommendations"
    )
