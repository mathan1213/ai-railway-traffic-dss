"""Conversion functions between domain (Pydantic) models and ORM models.

Keeps `app.models` framework-independent: only this module (and
`app.db` generally) knows about SQLAlchemy.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.models import (
    CandidateAction,
    FeatureContribution,
    GeoLocation,
    Recommendation,
    SafetyValidationResult,
    SafetyViolation,
    Signal,
    Station,
    Switch,
    Track,
    Train,
    TrainPosition,
)

from .models import (
    CandidateActionORM,
    RecommendationORM,
    SafetyValidationResultORM,
    SignalORM,
    StationORM,
    SwitchORM,
    TrackORM,
    TrainORM,
)


def _as_utc(value: datetime | None) -> datetime | None:
    """Re-attach UTC tzinfo lost on round-trip through SQLite.

    All datetimes are written as timezone-aware (enforced by the domain
    models). SQLite has no native timezone-aware column type, so
    SQLAlchemy's DateTime(timezone=True) silently returns naive
    datetimes on read for that backend. Since every write path here
    only ever accepts tz-aware input, it is safe to assume UTC when
    reconstructing domain models. Backends with real timezone support
    (e.g. PostgreSQL) already return tz-aware values, so this is a
    no-op there.
    """
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


# --- Station -----------------------------------------------------------

def station_to_orm(station: Station) -> StationORM:
    return StationORM(
        id=station.id,
        name=station.name,
        code=station.code,
        station_type=station.station_type,
        platform_count=station.platform_count,
        latitude=station.location.latitude if station.location else None,
        longitude=station.location.longitude if station.location else None,
        is_active=station.is_active,
    )


def station_from_orm(orm: StationORM) -> Station:
    location = None
    if orm.latitude is not None and orm.longitude is not None:
        location = GeoLocation(latitude=orm.latitude, longitude=orm.longitude)
    return Station(
        id=orm.id,
        name=orm.name,
        code=orm.code,
        station_type=orm.station_type,
        platform_count=orm.platform_count,
        location=location,
        is_active=orm.is_active,
    )


# --- Track ---------------------------------------------------------------

def track_to_orm(track: Track) -> TrackORM:
    return TrackORM(
        id=track.id,
        from_station_id=track.from_station_id,
        to_station_id=track.to_station_id,
        track_type=track.track_type,
        status=track.status,
        length_km=track.length_km,
        max_speed_kph=track.max_speed_kph,
        bidirectional=track.bidirectional,
        track_number=track.track_number,
    )


def track_from_orm(orm: TrackORM) -> Track:
    return Track(
        id=orm.id,
        from_station_id=orm.from_station_id,
        to_station_id=orm.to_station_id,
        track_type=orm.track_type,
        status=orm.status,
        length_km=orm.length_km,
        max_speed_kph=orm.max_speed_kph,
        bidirectional=orm.bidirectional,
        track_number=orm.track_number,
    )


# --- Signal / Switch -------------------------------------------------------

def signal_to_orm(signal: Signal) -> SignalORM:
    return SignalORM(
        id=signal.id,
        track_id=signal.track_id,
        position_km=signal.position_km,
        aspect=signal.aspect,
        is_automatic=signal.is_automatic,
    )


def signal_from_orm(orm: SignalORM) -> Signal:
    return Signal(
        id=orm.id,
        track_id=orm.track_id,
        position_km=orm.position_km,
        aspect=orm.aspect,
        is_automatic=orm.is_automatic,
    )


def switch_to_orm(switch: Switch) -> SwitchORM:
    return SwitchORM(
        id=switch.id,
        track_id=switch.track_id,
        position_km=switch.position_km,
        position=switch.position,
        is_locked=switch.is_locked,
    )


def switch_from_orm(orm: SwitchORM) -> Switch:
    return Switch(
        id=orm.id,
        track_id=orm.track_id,
        position_km=orm.position_km,
        position=orm.position,
        is_locked=orm.is_locked,
    )


# --- Train -----------------------------------------------------------------

def train_to_orm(train: Train) -> TrainORM:
    return TrainORM(
        id=train.id,
        identifier=train.identifier,
        train_type=train.train_type,
        status=train.status,
        priority=train.priority,
        max_speed_kph=train.max_speed_kph,
        current_speed_kph=train.current_speed_kph,
        position_track_id=train.position.track_id if train.position else None,
        position_offset_km=train.position.offset_km if train.position else None,
        scheduled_departure=train.scheduled_departure,
        scheduled_arrival=train.scheduled_arrival,
    )


def train_from_orm(orm: TrainORM) -> Train:
    position = None
    if orm.position_track_id is not None and orm.position_offset_km is not None:
        position = TrainPosition(
            track_id=orm.position_track_id, offset_km=orm.position_offset_km
        )
    return Train(
        id=orm.id,
        identifier=orm.identifier,
        train_type=orm.train_type,
        status=orm.status,
        priority=orm.priority,
        max_speed_kph=orm.max_speed_kph,
        current_speed_kph=orm.current_speed_kph,
        position=position,
        scheduled_departure=_as_utc(orm.scheduled_departure),
        scheduled_arrival=_as_utc(orm.scheduled_arrival),
    )


# --- CandidateAction ---------------------------------------------------------

def candidate_action_to_orm(action: CandidateAction) -> CandidateActionORM:
    return CandidateActionORM(
        id=action.id,
        conflict_id=action.conflict_id,
        train_id=action.train_id,
        action_type=action.action_type,
        parameters=action.parameters,
        generated_at=action.generated_at,
        estimated_delay_minutes=action.estimated_delay_minutes,
        description=action.description,
    )


def candidate_action_from_orm(orm: CandidateActionORM) -> CandidateAction:
    return CandidateAction(
        id=orm.id,
        conflict_id=orm.conflict_id,
        train_id=orm.train_id,
        action_type=orm.action_type,
        parameters=orm.parameters,
        generated_at=_as_utc(orm.generated_at),
        estimated_delay_minutes=orm.estimated_delay_minutes,
        description=orm.description,
    )


# --- SafetyValidationResult ---------------------------------------------------

def safety_result_to_orm(result: SafetyValidationResult) -> SafetyValidationResultORM:
    return SafetyValidationResultORM(
        candidate_action_id=result.candidate_action_id,
        passed=result.passed,
        violations=[v.model_dump() for v in result.violations],
        validated_at=result.validated_at,
    )


def safety_result_from_orm(orm: SafetyValidationResultORM) -> SafetyValidationResult:
    return SafetyValidationResult(
        candidate_action_id=orm.candidate_action_id,
        passed=orm.passed,
        violations=[SafetyViolation(**v) for v in orm.violations],
        validated_at=_as_utc(orm.validated_at),
    )


# --- Recommendation ------------------------------------------------------------

def recommendation_to_orm(rec: Recommendation) -> RecommendationORM:
    return RecommendationORM(
        id=rec.id,
        candidate_action_id=rec.candidate_action_id,
        conflict_id=rec.conflict_id,
        rank=rec.rank,
        risk_score=rec.risk_score,
        confidence=rec.confidence,
        explanation=[fc.model_dump() for fc in rec.explanation],
        generated_at=rec.generated_at,
    )


def recommendation_from_orm(orm: RecommendationORM) -> Recommendation:
    return Recommendation(
        id=orm.id,
        candidate_action_id=orm.candidate_action_id,
        conflict_id=orm.conflict_id,
        rank=orm.rank,
        risk_score=orm.risk_score,
        confidence=orm.confidence,
        explanation=[FeatureContribution(**fc) for fc in orm.explanation],
        generated_at=_as_utc(orm.generated_at),
    )
