from app.db.converters import station_from_orm, station_to_orm
from app.db.models import StationORM
from app.models import GeoLocation, Station, StationType


def test_station_roundtrip_with_location(db_session):
    station = Station(
        id="S1",
        name="Central",
        code="ctl",
        station_type=StationType.JUNCTION,
        platform_count=4,
        location=GeoLocation(latitude=12.5, longitude=77.5),
        is_active=True,
    )

    db_session.add(station_to_orm(station))
    db_session.commit()

    loaded = db_session.get(StationORM, "S1")
    restored = station_from_orm(loaded)

    assert restored == station
    assert restored.code == "CTL"  # normalized by the domain model


def test_station_roundtrip_without_location(db_session):
    station = Station(id="S2", name="Halt", code="H2", station_type=StationType.HALT)

    db_session.add(station_to_orm(station))
    db_session.commit()

    loaded = db_session.get(StationORM, "S2")
    restored = station_from_orm(loaded)

    assert restored.location is None
    assert restored == station
