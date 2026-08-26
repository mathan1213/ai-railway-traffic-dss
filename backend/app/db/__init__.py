"""Persistence layer (SQLAlchemy).

Infrastructure module: converts between the framework-independent
domain models in `app.models` and relational storage. Must not be
treated as a linear business-module dependency (see CLAUDE.md).
"""
from .models import (
    Base,
    CandidateActionORM,
    RecommendationORM,
    SafetyValidationResultORM,
    SignalORM,
    StationORM,
    SwitchORM,
    TrackORM,
    TrainORM,
)
from .session import SessionLocal, engine, get_db, init_db

__all__ = [
    "Base",
    "StationORM",
    "TrackORM",
    "SignalORM",
    "SwitchORM",
    "TrainORM",
    "CandidateActionORM",
    "SafetyValidationResultORM",
    "RecommendationORM",
    "engine",
    "SessionLocal",
    "get_db",
    "init_db",
]
