"""Edge TTS engine: a timed-out subprocess must not outlive the call (#318).

The engine is driven with stand-in child processes (a Python interpreter
that sleeps), so neither ``edge-tts`` nor ``ffmpeg`` needs to be installed.
"""

from __future__ import annotations

import asyncio
import sys
from types import SimpleNamespace

import pytest

from stackchan_mcp.tts.edge_tts import EdgeTTSEngine

_HANG = "import time; time.sleep(60)"
_EXIT_OK = "pass"


@pytest.fixture
def spawned(monkeypatch):
    """Replace subprocess creation with scripted stand-ins.

    Each call to ``asyncio.create_subprocess_exec`` pops the next script
    from ``spawned.scripts`` and runs it with the current interpreter,
    ignoring the engine's arguments. The created processes are recorded
    in ``spawned.procs`` and killed at teardown if still running, so a
    failing test does not leak a sleeping child.
    """
    real_exec = asyncio.create_subprocess_exec

    state = SimpleNamespace(scripts=[], procs=[])

    async def fake_exec(*_args, **kwargs):
        proc = await real_exec(sys.executable, "-c", state.scripts.pop(0), **kwargs)
        state.procs.append(proc)
        return proc

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_exec)
    yield state

    for proc in state.procs:
        if proc.returncode is None:
            proc.kill()


def _assert_reaped(proc: asyncio.subprocess.Process) -> None:
    # Check the state the engine left the child in, without waiting on it
    # here: returncode is only set once the process has exited and been
    # reaped.
    assert proc.returncode is not None, "subprocess still running"


@pytest.mark.asyncio
async def test_edge_tts_subprocess_killed_on_timeout(spawned):
    spawned.scripts = [_HANG]
    engine = EdgeTTSEngine(timeout_seconds=0.3)

    with pytest.raises(TimeoutError):
        await engine.synthesize("hello")

    assert len(spawned.procs) == 1
    _assert_reaped(spawned.procs[0])


@pytest.mark.asyncio
async def test_ffmpeg_subprocess_killed_on_timeout(spawned):
    spawned.scripts = [_EXIT_OK, _HANG]
    engine = EdgeTTSEngine(timeout_seconds=0.3)

    with pytest.raises(TimeoutError):
        await engine.synthesize("hello")

    assert len(spawned.procs) == 2
    _assert_reaped(spawned.procs[1])


@pytest.mark.asyncio
async def test_subprocess_killed_when_caller_cancels(spawned):
    spawned.scripts = [_HANG]
    engine = EdgeTTSEngine(timeout_seconds=30)

    task = asyncio.create_task(engine.synthesize("hello"))
    while not spawned.procs:
        await asyncio.sleep(0.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    _assert_reaped(spawned.procs[0])
