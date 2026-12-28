"""The HTTP TTS engines bound a whole synthesis call, not each chunk (#368).

httpx applies its ``timeout`` per operation, so a server that keeps
trickling bytes at intervals shorter than the read timeout can hold a
request open indefinitely. These tests feed every engine such a
slow-drip response and check that ``timeout_seconds`` still acts as a
deadline for the call as a whole.

``httpx.MockTransport`` does not enforce httpx's own timeouts at all,
which is fine here: the drip interval is shorter than the engine's
timeout, so a real transport would not fire its per-read timeout either.
"""

from __future__ import annotations

import asyncio
import time

import pytest

httpx = pytest.importorskip("httpx")

from stackchan_mcp.tts.elevenlabs import ElevenLabsEngine  # noqa: E402
from stackchan_mcp.tts.fish_audio import FishAudioEngine  # noqa: E402
from stackchan_mcp.tts.irodori import IrodoriEngine  # noqa: E402
from stackchan_mcp.tts.voicevox import VoicevoxEngine  # noqa: E402

#: Overall budget handed to each engine under test.
_DEADLINE_S = 0.3

#: One chunk every 50 ms for 2 s: each gap is well under the deadline,
#: but the response as a whole takes far longer than it.
_DRIP_INTERVAL_S = 0.05
_DRIP_CHUNKS = 40

#: Safety net so a regression fails the test instead of hanging the run.
_TEST_GUARD_S = 10.0


async def _slow_drip():
    for _ in range(_DRIP_CHUNKS):
        await asyncio.sleep(_DRIP_INTERVAL_S)
        yield b" "


async def _drop_mid_stream():
    yield b" "
    raise httpx.ReadError("peer closed connection mid-body")


def _transport(stream_factory) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=stream_factory())

    return httpx.MockTransport(handler)


def _voicevox(transport, monkeypatch):
    return VoicevoxEngine(
        url="http://voicevox.test:50021",
        timeout_seconds=_DEADLINE_S,
        transport=transport,
    )


def _irodori(transport, monkeypatch):
    return IrodoriEngine(
        url="http://irodori.test/api/synthesize",
        timeout_seconds=_DEADLINE_S,
        transport=transport,
    )


def _elevenlabs(transport, monkeypatch):
    monkeypatch.delenv("STACKCHAN_ELEVENLABS_KEY", raising=False)
    monkeypatch.delenv("STACKCHAN_ELEVEN_DEFAULT_SPEAKER", raising=False)
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    return ElevenLabsEngine(timeout_seconds=_DEADLINE_S, transport=transport)


def _fish_audio(transport, monkeypatch):
    for var in (
        "STACKCHAN_FISH_AUDIO_MODEL",
        "STACKCHAN_FISH_AUDIO_BACKEND",
        "STACKCHAN_FISH_AUDIO_URL",
    ):
        monkeypatch.delenv(var, raising=False)
    return FishAudioEngine(
        api_key="test-key",
        timeout_seconds=_DEADLINE_S,
        transport=transport,
    )


_ENGINES = pytest.mark.parametrize(
    "make_engine",
    [_voicevox, _irodori, _elevenlabs, _fish_audio],
    ids=["voicevox", "irodori", "elevenlabs", "fish-audio"],
)

#: ElevenLabs takes a raw voice ID through ``speaker_id``, so no voice map
#: is needed; the other engines ignore it or accept an int.
_SPEAKER_OPTS = {"speaker_id": "21m00Tcm4TlvDq8ikWAM"}


@_ENGINES
@pytest.mark.asyncio
async def test_slow_drip_response_hits_overall_deadline(make_engine, monkeypatch):
    """A response that trickles bytes cannot outlive ``timeout_seconds``."""
    engine = make_engine(_transport(_slow_drip), monkeypatch)
    opts = _SPEAKER_OPTS if isinstance(engine, ElevenLabsEngine) else {}

    started = time.monotonic()
    with pytest.raises(TimeoutError, match="did not finish within"):
        await asyncio.wait_for(
            engine.synthesize("hello", **opts), timeout=_TEST_GUARD_S
        )
    elapsed = time.monotonic() - started

    # The drip alone would take _DRIP_CHUNKS * _DRIP_INTERVAL_S = 2 s.
    assert elapsed < 1.0


@_ENGINES
@pytest.mark.asyncio
async def test_mid_stream_disconnect_surfaces_transport_error(
    make_engine, monkeypatch
):
    """A connection dropped mid-body still fails fast as an httpx error."""
    engine = make_engine(_transport(_drop_mid_stream), monkeypatch)
    opts = _SPEAKER_OPTS if isinstance(engine, ElevenLabsEngine) else {}

    with pytest.raises(httpx.ReadError):
        await asyncio.wait_for(
            engine.synthesize("hello", **opts), timeout=_TEST_GUARD_S
        )
