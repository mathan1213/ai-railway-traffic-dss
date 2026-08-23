from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.candidate_action import ActionType, CandidateAction


def test_candidate_action_valid():
    ca = CandidateAction(
        id="ca-1",
        conflict_id="cf-1",
        train_id="tn-1",
        action_type=ActionType.HOLD,
        parameters={"hold_minutes": 5},
        generated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
    )
    assert ca.parameters["hold_minutes"] == 5
    assert ca.estimated_delay_minutes is None


def test_candidate_action_naive_timestamp_rejected():
    with pytest.raises(ValidationError):
        CandidateAction(
            id="ca-2",
            conflict_id="cf-1",
            train_id="tn-1",
            action_type=ActionType.REROUTE,
            generated_at=datetime(2026, 8, 23, 10, 0),  # naive
        )


def test_candidate_action_negative_delay_rejected():
    with pytest.raises(ValidationError):
        CandidateAction(
            id="ca-3",
            conflict_id="cf-1",
            train_id="tn-1",
            action_type=ActionType.SPEED_ADJUSTMENT,
            generated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
            estimated_delay_minutes=-1,
        )


def test_candidate_action_default_parameters_empty_dict():
    ca = CandidateAction(
        id="ca-4",
        conflict_id="cf-1",
        train_id="tn-1",
        action_type=ActionType.CANCEL_STOP,
        generated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
    )
    assert ca.parameters == {}


def test_candidate_action_json_roundtrip():
    ca = CandidateAction(
        id="ca-5",
        conflict_id="cf-1",
        train_id="tn-1",
        action_type=ActionType.PLATFORM_CHANGE,
        generated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
        description="Move to platform 3",
    )
    restored = CandidateAction.model_validate_json(ca.model_dump_json())
    assert restored == ca
