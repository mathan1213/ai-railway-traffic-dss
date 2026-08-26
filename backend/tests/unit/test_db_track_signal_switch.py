from app.db.converters import (
    signal_from_orm,
    signal_to_orm,
    station_to_orm,
    switch_from_orm,
    switch_to_orm,
    track_from_orm,
    track_to_orm,
)
from app.db.models import SignalORM, StationORM, SwitchORM, TrackORM
from app.models import (
    Signal,
    SignalAspect,
    Station,
    StationType,
    Switch,
    SwitchPosition,
    Track,
    TrackStatus,
    TrackType,
)


def _make_track(db_session) -> Track:
    a = Station(id="A", name="Alpha", code="A1", station_type=StationType.TERMINAL)
    b = Station(id="B", name="Bravo", code="B1", station_type=StationType.TERMINAL)
    db_session.add_all([station_to_orm(a), station_to_orm(b)])
    db_session.commit()

    track = Track(
        id="T1",
        from_station_id="A",
        to_station_id="B",
        track_type=TrackType.MAINLINE,
        status=TrackStatus.OPERATIONAL,
        length_km=10.5,
        max_speed_kph=120.0,
    )
    db_session.add(track_to_orm(track))
    db_session.commit()
    return track


def test_track_roundtrip(db_session):
    track = _make_track(db_session)

    loaded = db_session.get(TrackORM, "T1")
    restored = track_from_orm(loaded)

    assert restored == track


def test_signal_roundtrip(db_session):
    _make_track(db_session)

    signal = Signal(id="SIG1", track_id="T1", position_km=2.0, aspect=SignalAspect.GREEN)
    db_session.add(signal_to_orm(signal))
    db_session.commit()

    loaded = db_session.get(SignalORM, "SIG1")
    restored = signal_from_orm(loaded)

    assert restored == signal


def test_switch_roundtrip(db_session):
    _make_track(db_session)

    switch = Switch(
        id="SW1", track_id="T1", position_km=5.0, position=SwitchPosition.REVERSE, is_locked=True
    )
    db_session.add(switch_to_orm(switch))
    db_session.commit()

    loaded = db_session.get(SwitchORM, "SW1")
    restored = switch_from_orm(loaded)

    assert restored == switch
