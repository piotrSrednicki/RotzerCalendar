"""Tests for test android authorization."""

import asyncio
import json
import sys
from types import ModuleType

import pytest

from rotzercalendar.services.android_authorization import (
    AndroidAuthorizationError,
    _parse_response,
    _read_access_token,
    _read_error_message,
    authorize_drive_access,
)


class FakeNativePlugin:
    """Provide the Fake Native Plugin test fixture."""

    def __init__(self, result: str) -> None:
        """Initialize the instance."""
        self.beginAuthorization = lambda: "started"
        self.pollAuthorizationResult = lambda: result


def install_fake_jnius(
    monkeypatch: pytest.MonkeyPatch,
    plugin: FakeNativePlugin,
) -> None:
    """Perform the install fake jnius operation."""
    jnius = ModuleType("jnius")
    jnius.JavaException = RuntimeError  # type: ignore[attr-defined]
    jnius.autoclass = lambda _: plugin  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "jnius", jnius)


def test_android_authorization_returns_native_drive_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization returns native drive token."""
    install_fake_jnius(
        monkeypatch,
        FakeNativePlugin(
            json.dumps({"status": "success", "access_token": "native-token"})
        ),
    )

    assert asyncio.run(authorize_drive_access()) == "native-token"


def test_android_authorization_surfaces_user_denial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization surfaces user denial."""
    install_fake_jnius(
        monkeypatch,
        FakeNativePlugin(
            json.dumps(
                {"status": "error", "message": "Google Drive access was not granted."}
            )
        ),
    )

    with pytest.raises(AndroidAuthorizationError):
        asyncio.run(authorize_drive_access())


def test_android_authorization_rejects_unavailable_native_plugin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization rejects unavailable native plugin."""
    jnius = ModuleType("jnius")
    jnius.JavaException = RuntimeError  # type: ignore[attr-defined]
    unavailable_plugin = FakeNativePlugin("")
    unavailable_plugin.beginAuthorization = lambda: "unavailable"
    jnius.autoclass = lambda _: unavailable_plugin  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "jnius", jnius)

    with pytest.raises(AndroidAuthorizationError):
        asyncio.run(authorize_drive_access())


def test_android_authorization_rejects_malformed_native_response() -> None:
    """Test android authorization rejects malformed native response."""
    with pytest.raises(AndroidAuthorizationError):
        _parse_response("not-json")


def test_android_authorization_rejects_success_without_token() -> None:
    """Test android authorization rejects success without token."""
    with pytest.raises(AndroidAuthorizationError):
        _read_access_token('{"status":"success"}')


def test_android_authorization_reports_missing_jnius(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization reports missing jnius."""

    def missing_module(_: str) -> ModuleType:
        """Perform the missing module operation."""
        raise ImportError("jnius unavailable")

    monkeypatch.setattr(
        "rotzercalendar.services.android_authorization.import_module", missing_module
    )

    with pytest.raises(AndroidAuthorizationError, match="tylko w aplikacji Android"):
        asyncio.run(authorize_drive_access())


def test_android_authorization_wraps_plugin_start_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization wraps plugin start failure."""
    plugin = FakeNativePlugin("")
    plugin.beginAuthorization = lambda: (_ for _ in ()).throw(RuntimeError("failed"))
    install_fake_jnius(monkeypatch, plugin)

    with pytest.raises(AndroidAuthorizationError, match="uruchomić natywnego"):
        asyncio.run(authorize_drive_access())


def test_android_authorization_wraps_plugin_poll_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization wraps plugin poll failure."""
    plugin = FakeNativePlugin("")
    plugin.pollAuthorizationResult = lambda: (_ for _ in ()).throw(
        RuntimeError("failed")
    )
    install_fake_jnius(monkeypatch, plugin)

    with pytest.raises(AndroidAuthorizationError, match="odczytać wyniku"):
        asyncio.run(authorize_drive_access())


def test_android_authorization_waits_for_pending_response_then_returns_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization waits for pending response then returns token."""
    responses = iter(
        [
            json.dumps({"status": "pending"}),
            json.dumps({"status": "success", "access_token": "later-token"}),
        ]
    )
    plugin = FakeNativePlugin("")
    plugin.pollAuthorizationResult = lambda: next(responses)
    install_fake_jnius(monkeypatch, plugin)
    sleeps: list[float] = []

    async def record_sleep(delay: float) -> None:
        """Perform the record sleep operation."""
        sleeps.append(delay)

    monkeypatch.setattr(
        "rotzercalendar.services.android_authorization.asyncio.sleep", record_sleep
    )

    assert asyncio.run(authorize_drive_access()) == "later-token"
    assert len(sleeps) == 1


def test_android_authorization_times_out_after_pending_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization times out after pending response."""
    install_fake_jnius(monkeypatch, FakeNativePlugin(json.dumps({"status": "pending"})))
    times = iter((0.0, 0.0, 181.0))
    monkeypatch.setattr(
        "rotzercalendar.services.android_authorization.monotonic",
        lambda: next(times),
    )

    async def no_sleep(_: float) -> None:
        """Perform the no sleep operation."""
        return

    monkeypatch.setattr(
        "rotzercalendar.services.android_authorization.asyncio.sleep", no_sleep
    )

    with pytest.raises(AndroidAuthorizationError, match="Spróbuj ponownie"):
        asyncio.run(authorize_drive_access())


def test_android_authorization_uses_default_error_message_when_missing() -> None:
    """Test android authorization uses default error message when missing."""
    assert _read_error_message('{"status":"error","message":null}').startswith(
        "Nie udało się"
    )


def test_android_authorization_rejects_non_object_response() -> None:
    """Test android authorization rejects non object response."""
    with pytest.raises(AndroidAuthorizationError, match="nieprawidłową odpowiedź"):
        _parse_response("[]")
