from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.safety_result import (
    SafetySeverity,
    SafetyValidationResult,
    SafetyViolation,
)


def test_safety_result_passed_no_violations():
    res = SafetyValidationResult(
        candidate_action_id="ca-1",
        passed=True,
        validated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
    )
    assert res.violations == []


def test_safety_result_naive_timestamp_rejected():
    with pytest.raises(ValidationError):
        SafetyValidationResult(
            candidate_action_id="ca-1",
            passed=True,
            validated_at=datetime(2026, 8, 23, 10, 0),  # naive
        )


def test_safety_result_critical_violation_cannot_pass():
    with pytest.raises(ValidationError):
        SafetyValidationResult(
            candidate_action_id="ca-2",
            passed=True,
            violations=[
                SafetyViolation(
                    rule_id="R-01",
                    description="Minimum headway violated",
                    severity=SafetySeverity.CRITICAL,
                )
            ],
            validated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
        )


def test_safety_result_critical_violation_with_failed_pass_is_valid():
    res = SafetyValidationResult(
        candidate_action_id="ca-3",
        passed=False,
        violations=[
            SafetyViolation(
                rule_id="R-01",
                description="Minimum headway violated",
                severity=SafetySeverity.CRITICAL,
            )
        ],
        validated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
    )
    assert res.passed is False
    assert res.violations[0].severity == SafetySeverity.CRITICAL


def test_safety_result_advisory_violation_can_pass():
    res = SafetyValidationResult(
        candidate_action_id="ca-4",
        passed=True,
        violations=[
            SafetyViolation(
                rule_id="R-02",
                description="Non-blocking advisory",
                severity=SafetySeverity.ADVISORY,
            )
        ],
        validated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
    )
    assert res.passed is True
