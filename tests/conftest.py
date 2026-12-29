"""Gemeinsame Fixtures."""

from typing import Any
from unittest.mock import MagicMock

import pytest
from ring_doorbell.listen.eventlistener import RingEventListener


def setze_gestartet(listener: Any, gestartet: bool) -> None:
    """Startmerker des Listeners setzen, passend zur Fassung von ring_doorbell.

    Bis 0.9.x ein Attribut, ab 0.10 aus der laufenden Hintergrundaufgabe abgeleitet.
    """
    if isinstance(getattr(RingEventListener, "started", None), property):
        listener.session_refresh_task = MagicMock() if gestartet else None
    else:
        listener.started = gestartet


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Benutzerdefinierte Integrationen erlauben."""
    return
