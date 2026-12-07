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
        """Initialize the instance.

        Args:
            result (str): Result returned by the fake operation.
        """
        self.beginAuthorization = lambda: "started"
        self.pollAuthorizationResult = lambda: result


def install_fake_jnius(
    monkeypatch: pytest.MonkeyPatch,
    plugin: FakeNativePlugin,
) -> None:
    """Perform the install fake jnius operation.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.
        plugin (FakeNativePlugin): Fake native plugin installed for the test.

    Returns:
        None: No value is returned.
    """
    jnius = ModuleType("jnius")
    jnius.JavaException = RuntimeError  # type: ignore[attr-defined]
    jnius.autoclass = lambda _: plugin  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "jnius", jnius)


@pytest.fixture
def fake_native_plugin() -> FakeNativePlugin:
    """Create a native plugin with a pending authorization response.

    Returns:
        FakeNativePlugin: Fake plugin usable by Android authorization tests.
    """
    return FakeNativePlugin(json.dumps({"status": "pending"}))


@pytest.fixture
def pending_native_plugin(
    monkeypatch: pytest.MonkeyPatch,
    fake_native_plugin: FakeNativePlugin,
) -> FakeNativePlugin:
    """Install a pending fake native plugin for authorization tests.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch modules.
        fake_native_plugin (FakeNativePlugin): Pending plugin returned by the fixture.

    Returns:
        FakeNativePlugin: Installed pending plugin.
    """
    install_fake_jnius(monkeypatch, fake_native_plugin)
    return fake_native_plugin


def test_android_authorization_returns_native_drive_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization returns native drive token.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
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
    """Test android authorization surfaces user denial.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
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
    """Test android authorization rejects unavailable native plugin.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    jnius = ModuleType("jnius")
    jnius.JavaException = RuntimeError  # type: ignore[attr-defined]
    unavailable_plugin = FakeNativePlugin("")
    unavailable_plugin.beginAuthorization = lambda: "unavailable"
    jnius.autoclass = lambda _: unavailable_plugin  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "jnius", jnius)

    with pytest.raises(AndroidAuthorizationError):
        asyncio.run(authorize_drive_access())


def test_android_authorization_rejects_malformed_native_response() -> None:
    """Test android authorization rejects malformed native response.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(AndroidAuthorizationError):
        _parse_response("not-json")


def test_android_authorization_rejects_success_without_token() -> None:
    """Test android authorization rejects success without token.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(AndroidAuthorizationError):
        _read_access_token('{"status":"success"}')


def test_android_authorization_reports_missing_jnius(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization reports missing jnius.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    def missing_module(_: str) -> ModuleType:
        """Perform the missing module operation.

        Returns:
            ModuleType: Value produced by missing module.

        Raises:
            ImportError: If an optional module cannot be imported.
        """
        raise ImportError("jnius unavailable")

    monkeypatch.setattr(
        "rotzercalendar.services.android_authorization.import_module", missing_module
    )

    with pytest.raises(AndroidAuthorizationError, match="tylko w aplikacji Android"):
        asyncio.run(authorize_drive_access())


def test_android_authorization_wraps_plugin_start_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization wraps plugin start failure.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    plugin = FakeNativePlugin("")
    plugin.beginAuthorization = lambda: (_ for _ in ()).throw(RuntimeError("failed"))
    install_fake_jnius(monkeypatch, plugin)

    with pytest.raises(AndroidAuthorizationError, match="uruchomić natywnego"):
        asyncio.run(authorize_drive_access())


def test_android_authorization_wraps_plugin_poll_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android authorization wraps plugin poll failure.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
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
    """Test android authorization waits for pending response then returns token.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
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
        """Perform the record sleep operation.

        Args:
            delay (float): Value used by record sleep.

        Returns:
            None: No value is returned.
        """
        sleeps.append(delay)

    monkeypatch.setattr(
        "rotzercalendar.services.android_authorization.asyncio.sleep", record_sleep
    )

    assert asyncio.run(authorize_drive_access()) == "later-token"
    assert len(sleeps) == 1


def test_android_authorization_times_out_after_pending_response(
    monkeypatch: pytest.MonkeyPatch,
    pending_native_plugin: FakeNativePlugin,
) -> None:
    """Test android authorization times out after pending response.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.
        pending_native_plugin (FakeNativePlugin): Installed pending native plugin.

    Returns:
        None: No value is returned.
    """
    del pending_native_plugin
    times = iter((0.0, 0.0, 181.0))
    monkeypatch.setattr(
        "rotzercalendar.services.android_authorization.monotonic",
        lambda: next(times),
    )

    async def no_sleep(_: float) -> None:
        """Perform the no sleep operation.

        Returns:
            None: No value is returned.
        """
        return

    monkeypatch.setattr(
        "rotzercalendar.services.android_authorization.asyncio.sleep", no_sleep
    )

    with pytest.raises(AndroidAuthorizationError, match="Spróbuj ponownie"):
        asyncio.run(authorize_drive_access())


def test_android_authorization_uses_default_error_message_when_missing() -> None:
    """Test android authorization uses default error message when missing.

    Returns:
        None: No value is returned.
    """
    assert _read_error_message('{"status":"error","message":null}').startswith(
        "Nie udało się"
    )


def test_android_authorization_rejects_non_object_response() -> None:
    """Test android authorization rejects non object response.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(AndroidAuthorizationError, match="nieprawidłową odpowiedź"):
        _parse_response("[]")
