from datetime import datetime, timezone

from app.db.converters import (
    candidate_action_from_orm,
    candidate_action_to_orm,
    recommendation_from_orm,
    recommendation_to_orm,
    safety_result_from_orm,
    safety_result_to_orm,
    train_to_orm,
)
from app.db.models import CandidateActionORM, RecommendationORM, SafetyValidationResultORM
from app.models import (
    ActionType,
    CandidateAction,
    FeatureContribution,
    Recommendation,
    SafetySeverity,
    SafetyValidationResult,
    SafetyViolation,
    Train,
    TrainType,
)

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def _seed_train(db_session) -> None:
    train = Train(id="TR1", identifier="101", train_type=TrainType.PASSENGER, max_speed_kph=100.0)
    db_session.add(train_to_orm(train))
    db_session.commit()


def _seed_action(db_session) -> CandidateAction:
    _seed_train(db_session)
    action = CandidateAction(
        id="CA1",
        conflict_id="CONF1",
        train_id="TR1",
        action_type=ActionType.HOLD,
        parameters={"hold_minutes": 5},
        generated_at=NOW,
        estimated_delay_minutes=5.0,
        description="Hold train at signal",
    )
    db_session.add(candidate_action_to_orm(action))
    db_session.commit()
    return action


def test_candidate_action_roundtrip(db_session):
    action = _seed_action(db_session)

    loaded = db_session.get(CandidateActionORM, "CA1")
    restored = candidate_action_from_orm(loaded)

    assert restored == action


def test_safety_result_roundtrip(db_session):
    _seed_action(db_session)

    result = SafetyValidationResult(
        candidate_action_id="CA1",
        passed=False,
        violations=[
            SafetyViolation(
                rule_id="R1", description="Minimum headway violated", severity=SafetySeverity.WARNING
            )
        ],
        validated_at=NOW,
    )
    db_session.add(safety_result_to_orm(result))
    db_session.commit()

    loaded = db_session.get(SafetyValidationResultORM, "CA1")
    restored = safety_result_from_orm(loaded)

    assert restored == result


def test_recommendation_roundtrip(db_session):
    _seed_action(db_session)

    rec = Recommendation(
        id="REC1",
        candidate_action_id="CA1",
        conflict_id="CONF1",
        rank=1,
        risk_score=0.75,
        confidence=0.9,
        explanation=[
            FeatureContribution(feature_name="delay_minutes", contribution=0.4, feature_value=5.0)
        ],
        generated_at=NOW,
    )
    db_session.add(recommendation_to_orm(rec))
    db_session.commit()

    loaded = db_session.get(RecommendationORM, "REC1")
    restored = recommendation_from_orm(loaded)

    assert restored == rec
