from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.recommendation import FeatureContribution, Recommendation


def test_recommendation_valid():
    rec = Recommendation(
        id="rec-1",
        candidate_action_id="ca-1",
        conflict_id="cf-1",
        rank=1,
        risk_score=0.72,
        confidence=0.9,
        generated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
    )
    assert rec.explanation == []


def test_recommendation_risk_score_out_of_bounds_rejected():
    with pytest.raises(ValidationError):
        Recommendation(
            id="rec-2",
            candidate_action_id="ca-1",
            conflict_id="cf-1",
            rank=1,
            risk_score=1.5,
            confidence=0.5,
            generated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
        )


def test_recommendation_rank_must_be_positive():
    with pytest.raises(ValidationError):
        Recommendation(
            id="rec-3",
            candidate_action_id="ca-1",
            conflict_id="cf-1",
            rank=0,
            risk_score=0.2,
            confidence=0.5,
            generated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
        )


def test_recommendation_naive_timestamp_rejected():
    with pytest.raises(ValidationError):
        Recommendation(
            id="rec-4",
            candidate_action_id="ca-1",
            conflict_id="cf-1",
            rank=1,
            risk_score=0.2,
            confidence=0.5,
            generated_at=datetime(2026, 8, 23, 10, 0),  # naive
        )


def test_recommendation_with_explanation_serializes():
    rec = Recommendation(
        id="rec-5",
        candidate_action_id="ca-1",
        conflict_id="cf-1",
        rank=2,
        risk_score=0.4,
        confidence=0.8,
        generated_at=datetime(2026, 8, 23, 10, 0, tzinfo=timezone.utc),
        explanation=[
            FeatureContribution(feature_name="headway_seconds", contribution=0.31, feature_value=45.0)
        ],
    )
    data = rec.model_dump()
    assert data["explanation"][0]["feature_name"] == "headway_seconds"
