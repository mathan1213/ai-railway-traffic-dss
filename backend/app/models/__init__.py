"""Domain / Pydantic models for the Railway Traffic DSS.

Framework-independent shared types used across ingestion, validation,
graph, state_manager, simulation, conflict_detection, prediction,
whatif, safety, optimization, ranking, orchestration, and the API layer.

These models must not import FastAPI, SQLAlchemy, NetworkX, SimPy,
XGBoost, SHAP, or OR-Tools.
"""

from .candidate_action import ActionType, CandidateAction
from .recommendation import FeatureContribution, Recommendation
from .safety_result import SafetySeverity, SafetyValidationResult, SafetyViolation
from .signal_switch import Signal, SignalAspect, Switch, SwitchPosition
from .station import GeoLocation, Station, StationType
from .track import Track, TrackStatus, TrackType
from .train import Train, TrainPosition, TrainStatus, TrainType

__all__ = [
    "GeoLocation",
    "Station",
    "StationType",
    "Track",
    "TrackStatus",
    "TrackType",
    "Signal",
    "SignalAspect",
    "Switch",
    "SwitchPosition",
    "Train",
    "TrainPosition",
    "TrainStatus",
    "TrainType",
    "ActionType",
    "CandidateAction",
    "SafetySeverity",
    "SafetyValidationResult",
    "SafetyViolation",
    "FeatureContribution",
    "Recommendation",
]
