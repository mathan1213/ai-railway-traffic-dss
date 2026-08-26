from datetime import datetime, timezone

from app.db.converters import station_to_orm, track_to_orm, train_from_orm, train_to_orm
from app.db.models import TrainORM
from app.models import (
    Station,
    StationType,
    Track,
    TrackType,
    Train,
    TrainPosition,
    TrainStatus,
    TrainType,
)


def _seed_track(db_session) -> None:
    a = Station(id="A", name="Alpha", code="A1", station_type=StationType.TERMINAL)
    b = Station(id="B", name="Bravo", code="B1", station_type=StationType.TERMINAL)
    db_session.add_all([station_to_orm(a), station_to_orm(b)])
    track = Track(
        id="T1", from_station_id="A", to_station_id="B", length_km=10.0, max_speed_kph=100.0
    )
    db_session.add(track_to_orm(track))
    db_session.commit()


def test_train_roundtrip_with_position(db_session):
    _seed_track(db_session)

    train = Train(
        id="TR1",
        identifier="12345",
        train_type=TrainType.EXPRESS,
        status=TrainStatus.RUNNING,
        priority=2,
        max_speed_kph=140.0,
        current_speed_kph=90.0,
        position=TrainPosition(track_id="T1", offset_km=3.5),
        scheduled_departure=datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc),
        scheduled_arrival=datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc),
    )
    db_session.add(train_to_orm(train))
    db_session.commit()

    loaded = db_session.get(TrainORM, "TR1")
    restored = train_from_orm(loaded)

    assert restored == train


def test_train_roundtrip_without_position(db_session):
    train = Train(
        id="TR2",
        identifier="99999",
        train_type=TrainType.FREIGHT,
        max_speed_kph=80.0,
    )
    db_session.add(train_to_orm(train))
    db_session.commit()

    loaded = db_session.get(TrainORM, "TR2")
    restored = train_from_orm(loaded)

    assert restored.position is None
    assert restored == train
