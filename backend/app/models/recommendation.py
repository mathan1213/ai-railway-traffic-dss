"""Domain model for ranked recommendations surfaced to dispatchers.

Framework-independent. Represents the output of
rank(safety_passed_actions, risk_scores, confidence) -> Recommendation[].
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FeatureContribution(BaseModel):
    """A single feature's contribution to a risk explanation (SHAP-style).

    Embedded here rather than as a standalone module because it is only
    ever produced and consumed as part of a Recommendation's explanation.
    """

    model_config = ConfigDict(extra="forbid")

    feature_name: str = Field(..., min_length=1)
    contribution: float
    feature_value: Optional[float] = None


class Recommendation(BaseModel):
    """A ranked, safety-passed candidate action recommended to a dispatcher."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    candidate_action_id: str = Field(..., min_length=1)
    conflict_id: str = Field(..., min_length=1)
    rank: int = Field(..., ge=1)
    risk_score: float = Field(..., ge=0.0, le=1.0)
    confidence: float = Field(..., ge=0.0, le=1.0)
    explanation: list[FeatureContribution] = Field(default_factory=list)
    generated_at: datetime

    @field_validator("generated_at")
    @classmethod
    def require_timezone(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("generated_at must be timezone-aware")
        return v
