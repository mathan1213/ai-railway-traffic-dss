"""Domain model for the output of independent safety validation.

Framework-independent. Represents the result of
validate_action(candidate_action, state_snapshot) -> SafetyValidationResult.
Must remain independent from prediction/optimization internals per
CLAUDE.md safety rules.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SafetySeverity(str, Enum):
    """Severity classification of a safety rule violation."""

    NONE = "NONE"
    ADVISORY = "ADVISORY"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class SafetyViolation(BaseModel):
    """A single rule violation identified during safety validation."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1, max_length=500)
    severity: SafetySeverity = SafetySeverity.WARNING


class SafetyValidationResult(BaseModel):
    """Result of safety-validating a single candidate action."""

    model_config = ConfigDict(extra="forbid")

    candidate_action_id: str = Field(..., min_length=1)
    passed: bool
    violations: list[SafetyViolation] = Field(default_factory=list)
    validated_at: datetime

    @field_validator("validated_at")
    @classmethod
    def require_timezone(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("validated_at must be timezone-aware")
        return v

    @model_validator(mode="after")
    def check_pass_consistency(self) -> "SafetyValidationResult":
        has_critical = any(v.severity == SafetySeverity.CRITICAL for v in self.violations)
        if has_critical and self.passed:
            raise ValueError("passed cannot be True when a CRITICAL violation is present")
        return self
