import pytest
from pydantic import ValidationError

from app.models.track import Track, TrackStatus, TrackType


def test_track_valid_defaults():
    t = Track(
        id="tr-1",
        from_station_id="st-1",
        to_station_id="st-2",
        length_km=12.5,
        max_speed_kph=120,
    )
    assert t.track_type == TrackType.MAINLINE
    assert t.status == TrackStatus.OPERATIONAL
    assert t.bidirectional is True
    assert t.track_number == 1


def test_track_same_endpoints_rejected():
    with pytest.raises(ValidationError):
        Track(
            id="tr-2",
            from_station_id="st-1",
            to_station_id="st-1",
            length_km=1.0,
            max_speed_kph=80,
        )


def test_track_non_positive_length_rejected():
    with pytest.raises(ValidationError):
        Track(
            id="tr-3",
            from_station_id="st-1",
            to_station_id="st-2",
            length_km=0,
            max_speed_kph=80,
        )


def test_track_excessive_speed_rejected():
    with pytest.raises(ValidationError):
        Track(
            id="tr-4",
            from_station_id="st-1",
            to_station_id="st-2",
            length_km=5.0,
            max_speed_kph=600,
        )


def test_track_serialization_roundtrip():
    t = Track(
        id="tr-5",
        from_station_id="st-1",
        to_station_id="st-2",
        length_km=3.2,
        max_speed_kph=90,
        status=TrackStatus.MAINTENANCE,
    )
    payload = t.model_dump_json()
    restored = Track.model_validate_json(payload)
    assert restored == t
