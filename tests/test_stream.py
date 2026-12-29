"""Sprechverbindung gegen einen nachgebauten Signalisierungsserver, mit der echten ring_doorbell.

Die übrigen Tests ersetzen den Stream. Dadurch blieb unbemerkt, dass ring_doorbell ab 0.10 die Verbindung mit aiohttp
statt mit websockets führt und jedes Gespräch bei der ersten Nachricht endete.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from aiohttp import ClientSession, WSMsgType, web
from aiohttp.test_utils import TestServer
import pytest
from ring_doorbell.exceptions import RingError

from custom_components.pm_ring_intercom import stream as modul

ANGEBOT = "v=0\r\no=- 1 1 IN IP4 0.0.0.0\r\nm=audio 9 X 0\r\na=sendrecv\r\n"


class Gegenstelle:
    """Spielt die Rolle von Ring."""

    def __init__(self) -> None:
        self.empfangen: list[dict[str, Any]] = []
        self.kopfzeilen: dict[str, str] = {}
        self.binaer = False
        self.ablehnen = False
        self.ws: web.WebSocketResponse | None = None
        self.getrennt = asyncio.Event()

    async def _senden(self, nachricht: dict[str, Any]) -> None:
        text = json.dumps(nachricht)
        await (self.ws.send_bytes(text.encode()) if self.binaer else self.ws.send_str(text))

    async def handler(self, request: web.Request) -> web.WebSocketResponse:
        self.kopfzeilen = dict(request.headers)
        self.ws = web.WebSocketResponse()
        await self.ws.prepare(request)
        async for msg in self.ws:
            if msg.type is not WSMsgType.TEXT:
                break
            daten = json.loads(msg.data)
            self.empfangen.append(daten)
            if daten["method"] == "live_view":
                if self.ablehnen:
                    await self._senden({"method": "close", "body": {"reason": {"code": 26, "text": "besetzt"}}})
                    continue
                await self._senden({"method": "session_created", "body": {"session_id": "S" * 40}})
                await self._senden({"method": "sdp", "body": {"sdp": ANGEBOT}})
                await self._senden({"method": "ice", "body": {"ice": "candidate:9", "mlineindex": 0}})
        self.getrennt.set()
        return self.ws

    def methoden(self) -> list[str]:
        return [d["method"] for d in self.empfangen]


@pytest.fixture
def expected_lingering_timers() -> bool:
    """aiohttp lässt den Zeitgeber seines Lebenszeichens (20 s) nach dem Schließen auslaufen."""
    return True


@pytest.fixture
async def ring(socket_enabled) -> AsyncIterator[tuple[Gegenstelle, Any]]:
    """Gegenstelle und ein Ring-Objekt, dessen Verbindungen dort landen."""
    gegenstelle = Gegenstelle()
    app = web.Application()
    app.router.add_get("/ws", gegenstelle.handler)
    server = TestServer(app)
    await server.start_server()
    sitzung = ClientSession()
    objekt = MagicMock()
    objekt.auth.session = sitzung
    objekt.async_query = AsyncMock(return_value=MagicMock(json=lambda: {"ticket": "t"}))
    echt = modul.connect

    def ohne_tls(uri: str, **kwargs: Any) -> Any:
        kwargs.pop("ssl")  # websockets lehnt TLS-Angaben bei ws:// ab
        return echt(uri, **kwargs)

    adresse = f"ws://127.0.0.1:{server.port}/ws?s={{}}&t={{}}"
    with (
        patch.object(modul, "RTC_STREAMING_WEB_SOCKET_ENDPOINT", adresse),
        patch.object(modul, "connect", ohne_tls),
    ):
        yield gegenstelle, objekt
    await sitzung.close()
    await server.close()


def _stream(objekt: Any, meldungen: list[Any], geschlossen: asyncio.Event) -> modul.IntercomWebRtcStream:
    async def _zu() -> None:
        geschlossen.set()

    return modul.IntercomWebRtcStream(
        objekt, 123456, keep_alive_timeout=None, on_message_callback=meldungen.append, on_close_callback=_zu
    )


async def _bis(bedingung: Any) -> None:
    async with asyncio.timeout(3):
        while not bedingung():
            await asyncio.sleep(0.01)


@pytest.mark.parametrize("binaer", [False, True])
async def test_gespraech_bleibt_offen(ring, binaer: bool) -> None:
    """Antwort und Kandidat kommen an, die Sitzung wird aktiviert und bleibt offen, bis sie jemand beendet."""
    gegenstelle, objekt = ring
    gegenstelle.binaer = binaer
    meldungen: list[Any] = []
    geschlossen = asyncio.Event()
    stream = _stream(objekt, meldungen, geschlossen)
    with patch.object(modul.IntercomWebRtcStream, "PING_TIME_SECONDS", 0.05):
        await stream.generate(ANGEBOT)
        await _bis(lambda: len(meldungen) >= 2)
        assert meldungen[0].answer == ANGEBOT
        assert meldungen[1].candidate == "candidate:9"
        await stream.on_ice_candidate("candidate:1", 0)
        await _bis(lambda: "ice" in gegenstelle.methoden() and "ping" in gegenstelle.methoden())
    assert stream.is_alive
    assert not geschlossen.is_set()
    assert not [m for m in meldungen if m.error_code]
    angebot = gegenstelle.empfangen[0]["body"]
    assert angebot["stream_options"] == {"audio_enabled": True, "video_enabled": False}
    assert angebot["sdp"] == ANGEBOT
    assert "activate_session" in gegenstelle.methoden()
    assert gegenstelle.kopfzeilen["User-Agent"] == "android:com.ringapp"
    assert any(z.startswith("<<") and "session_created" in z for z in stream.log)
    await stream.close()
    async with asyncio.timeout(3):
        await gegenstelle.getrennt.wait()


@pytest.mark.skipif(
    not modul._LIBRARY_CONNECTS,
    reason="ring_doorbell 0.9.x wartet beim Schließen auf sich selbst und meldet den Grund nicht",
)
async def test_ablehnung_wird_gemeldet(ring) -> None:
    """Lehnt Ring ab, kommen Grund und Ende an."""
    gegenstelle, objekt = ring
    gegenstelle.ablehnen = True
    meldungen: list[Any] = []
    geschlossen = asyncio.Event()
    stream = _stream(objekt, meldungen, geschlossen)
    await stream.generate(ANGEBOT)
    await _bis(lambda: meldungen)
    assert (meldungen[0].error_code, meldungen[0].error_message) == (26, "besetzt")
    assert geschlossen.is_set()
    assert not stream.is_alive


async def test_kein_verbindungsaufbau_ist_ringfehler(ring) -> None:
    """Ein Netzfehler beim Verbinden wird zum RingError, den die WebSocket-Schnittstelle meldet."""
    _, objekt = ring
    with (
        patch.object(modul, "RTC_STREAMING_WEB_SOCKET_ENDPOINT", "ws://127.0.0.1:1/{}?t={}"),
        pytest.raises(RingError),
    ):
        await _stream(objekt, [], asyncio.Event()).generate(ANGEBOT)
