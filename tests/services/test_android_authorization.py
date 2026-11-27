import asyncio
import json
import sys
from types import ModuleType

import pytest

from rotzercalendar.services.android_authorization import (
    AndroidAuthorizationError,
    _parse_response,
    _read_access_token,
    authorize_drive_access,
)


class FakeNativePlugin:
    def __init__(self, result: str) -> None:
        self.beginAuthorization = lambda: "started"
        self.pollAuthorizationResult = lambda: result


def install_fake_jnius(
    monkeypatch: pytest.MonkeyPatch,
    plugin: FakeNativePlugin,
) -> None:
    jnius = ModuleType("jnius")
    jnius.JavaException = RuntimeError  # type: ignore[attr-defined]
    jnius.autoclass = lambda _: plugin  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "jnius", jnius)


def test_android_authorization_returns_native_drive_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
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
    jnius = ModuleType("jnius")
    jnius.JavaException = RuntimeError  # type: ignore[attr-defined]
    unavailable_plugin = FakeNativePlugin("")
    unavailable_plugin.beginAuthorization = lambda: "unavailable"
    jnius.autoclass = lambda _: unavailable_plugin  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "jnius", jnius)

    with pytest.raises(AndroidAuthorizationError):
        asyncio.run(authorize_drive_access())


def test_android_authorization_rejects_malformed_native_response() -> None:
    with pytest.raises(AndroidAuthorizationError):
        _parse_response("not-json")


def test_android_authorization_rejects_success_without_token() -> None:
    with pytest.raises(AndroidAuthorizationError):
        _read_access_token('{"status":"success"}')
