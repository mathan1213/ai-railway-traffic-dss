import pytest
from pydantic import ValidationError

from app.models.signal_switch import Signal, SignalAspect, Switch, SwitchPosition


def test_signal_default_aspect_is_red():
    sig = Signal(id="sig-1", track_id="tr-1", position_km=2.0)
    assert sig.aspect == SignalAspect.RED
    assert sig.is_automatic is True


def test_signal_negative_position_rejected():
    with pytest.raises(ValidationError):
        Signal(id="sig-2", track_id="tr-1", position_km=-1.0)


def test_signal_invalid_aspect_rejected():
    with pytest.raises(ValidationError):
        Signal(id="sig-3", track_id="tr-1", position_km=1.0, aspect="PURPLE")


def test_switch_default_position_is_normal():
    sw = Switch(id="sw-1", track_id="tr-1", position_km=4.5)
    assert sw.position == SwitchPosition.NORMAL
    assert sw.is_locked is False


def test_switch_reverse_and_locked():
    sw = Switch(
        id="sw-2",
        track_id="tr-1",
        position_km=4.5,
        position=SwitchPosition.REVERSE,
        is_locked=True,
    )
    data = sw.model_dump()
    assert data["position"] == "REVERSE"
    assert data["is_locked"] is True
