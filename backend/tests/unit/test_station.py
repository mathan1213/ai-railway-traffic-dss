import pytest
from pydantic import ValidationError

from app.models.station import GeoLocation, Station, StationType


def test_station_valid_defaults():
    s = Station(id="st-1", name="Central", code="ctl")
    assert s.station_type == StationType.HALT
    assert s.platform_count == 1
    assert s.is_active is True
    assert s.code == "CTL"


def test_station_code_normalized_and_stripped():
    s = Station(id="st-2", name="  North Junction  ", code="  nj1  ")
    assert s.name == "North Junction"
    assert s.code == "NJ1"


def test_station_blank_name_rejected():
    with pytest.raises(ValidationError):
        Station(id="st-3", name="   ", code="X")


def test_station_invalid_platform_count_rejected():
    with pytest.raises(ValidationError):
        Station(
            id="st-4",
            name="Yard",
            code="YD",
            platform_count=0,
        )


def test_station_geolocation_bounds():
    with pytest.raises(ValidationError):
        GeoLocation(latitude=91.0, longitude=0.0)


def test_station_with_valid_location_serializes():
    s = Station(
        id="st-5",
        name="Junction West",
        code="JW",
        station_type=StationType.JUNCTION,
        location=GeoLocation(latitude=13.0827, longitude=80.2707),
    )

    data = s.model_dump()

    assert data["location"]["latitude"] == pytest.approx(13.0827)
    assert data["station_type"] == "JUNCTION"


def test_station_rejects_unknown_field():
    with pytest.raises(ValidationError):
        Station(
            id="st-6",
            name="X",
            code="X",
            unexpected_field=True,
        )