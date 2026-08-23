from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.train import Train, TrainPosition, TrainStatus, TrainType


def test_train_valid_minimal():
    t = Train(id="tn-1", identifier="12345", train_type=TrainType.PASSENGER, max_speed_kph=110)
    assert t.status == TrainStatus.SCHEDULED
    assert t.priority == 5
    assert t.current_speed_kph == 0.0


def test_train_naive_datetime_rejected():
    with pytest.raises(ValidationError):
        Train(
            id="tn-2",
            identifier="12346",
            train_type=TrainType.EXPRESS,
            max_speed_kph=140,
            scheduled_departure=datetime(2026, 8, 23, 9, 0, 0),  # naive
        )


def test_train_aware_datetime_accepted():
    t = Train(
        id="tn-3",
        identifier="12347",
        train_type=TrainType.FREIGHT,
        max_speed_kph=90,
        scheduled_departure=datetime(2026, 8, 23, 9, 0, 0, tzinfo=timezone.utc),
    )
    assert t.scheduled_departure.tzinfo is not None


def test_train_current_speed_exceeding_max_rejected():
    with pytest.raises(ValidationError):
        Train(
            id="tn-4",
            identifier="12348",
            train_type=TrainType.PASSENGER,
            max_speed_kph=80,
            current_speed_kph=120,
        )


def test_train_priority_out_of_range_rejected():
    with pytest.raises(ValidationError):
        Train(
            id="tn-5",
            identifier="12349",
            train_type=TrainType.PASSENGER,
            max_speed_kph=80,
            priority=0,
        )


def test_train_with_position_serializes():
    t = Train(
        id="tn-6",
        identifier="12350",
        train_type=TrainType.EMPTY_STOCK,
        max_speed_kph=60,
        position=TrainPosition(track_id="tr-1", offset_km=3.4),
    )
    data = t.model_dump()
    assert data["position"]["track_id"] == "tr-1"
