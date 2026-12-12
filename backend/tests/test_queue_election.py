import importlib.util

import pytest

from app.services import media_queue

HAS_FLOCK = importlib.util.find_spec("fcntl") is not None

needs_flock = pytest.mark.skipif(
    not HAS_FLOCK,
    reason="POSIX advisory locks only; on Windows the helper grants unconditionally by design",
)

@pytest.fixture
def lock_path(tmp_path) -> str:
    return str(tmp_path / "media-queue.lock")


def test_the_first_claimant_always_wins(lock_path):
    handle = media_queue.acquire_queue_worker_lock(lock_path)
    try:
        assert handle is not None
    finally:
        if hasattr(handle, "close"):
            handle.close()


@needs_flock
def test_a_second_claimant_is_refused(lock_path):
    first = media_queue.acquire_queue_worker_lock(lock_path)
    try:
        assert first is not None
        assert media_queue.acquire_queue_worker_lock(lock_path) is None
    finally:
        first.close()


@needs_flock
def test_the_lock_is_released_when_the_handle_is_closed(lock_path):
    first = media_queue.acquire_queue_worker_lock(lock_path)
    first.close()
    second = media_queue.acquire_queue_worker_lock(lock_path)
    try:
        assert second is not None
    finally:
        second.close()


def test_the_worker_exits_non_zero_when_it_loses(monkeypatch):
    from app import worker

    drained: list[str] = []

    async def _never() -> None:  # pragma: no cover - the assertion is that this is not reached
        drained.append("drained")

    monkeypatch.setattr(worker, "acquire_queue_worker_lock", lambda *a, **k: None)
    monkeypatch.setattr(worker, "_run", _never)
    with pytest.raises(SystemExit) as excinfo:
        worker.main()
    assert excinfo.value.code == 1
    assert drained == []


def test_the_worker_releases_the_lock_even_when_the_drain_raises(monkeypatch):
    from app import worker

    async def _boom() -> None:
        raise RuntimeError("engine gone")

    class _Handle:
        def __init__(self) -> None:
            self.closed = False

        def close(self) -> None:
            self.closed = True

    handle = _Handle()
    monkeypatch.setattr(worker, "acquire_queue_worker_lock", lambda *a, **k: handle)
    monkeypatch.setattr(worker, "_run", _boom)
    with pytest.raises(RuntimeError):
        worker.main()
    assert handle.closed
