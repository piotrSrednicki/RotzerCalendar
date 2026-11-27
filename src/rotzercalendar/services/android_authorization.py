"""Native Android Google Drive authorization bridge."""

from __future__ import annotations

import asyncio
import json
from importlib import import_module
from time import monotonic

_PLUGIN_CLASS = "com.rotzercalendar.driveauth.RotzerDriveAuthPlugin"
_AUTH_TIMEOUT_SECONDS = 180.0
_POLL_INTERVAL_SECONDS = 0.25


class AndroidAuthorizationError(RuntimeError):
    """A user-actionable Android Google authorization failure."""


async def authorize_drive_access() -> str:
    """Request a Drive access token through Google's native Android API."""
    try:
        jnius = import_module("jnius")
    except ImportError as error:
        raise AndroidAuthorizationError(
            "Natywne logowanie Google jest dostępne tylko w aplikacji Android."
        ) from error

    try:
        plugin = jnius.autoclass(_PLUGIN_CLASS)
        start_result = str(plugin.beginAuthorization())
    except Exception as error:
        raise AndroidAuthorizationError(
            "Nie można uruchomić natywnego logowania Google."
        ) from error

    if start_result != "started":
        raise AndroidAuthorizationError(
            "Usługa logowania Google nie jest dostępna w tej wersji aplikacji."
        )

    deadline = monotonic() + _AUTH_TIMEOUT_SECONDS
    while monotonic() < deadline:
        try:
            response = str(plugin.pollAuthorizationResult())
        except Exception as error:
            raise AndroidAuthorizationError(
                "Nie można odczytać wyniku logowania Google."
            ) from error
        access_token = _read_access_token(response)
        if access_token is not None:
            return access_token
        if _is_authorization_error(response):
            raise AndroidAuthorizationError(_read_error_message(response))
        await asyncio.sleep(_POLL_INTERVAL_SECONDS)

    raise AndroidAuthorizationError(
        "Logowanie Google nie zostało zakończone. Spróbuj ponownie."
    )


def _read_access_token(response: str) -> str | None:
    result = _parse_response(response)
    if result.get("status") != "success":
        return None
    access_token = result.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise AndroidAuthorizationError(
            "Google nie zwróciło prawidłowego tokenu dostępu."
        )
    return access_token


def _is_authorization_error(response: str) -> bool:
    return _parse_response(response).get("status") == "error"


def _read_error_message(response: str) -> str:
    result = _parse_response(response)
    message = result.get("message")
    if isinstance(message, str) and message:
        return message
    return "Nie udało się uzyskać dostępu do Google Drive."


def _parse_response(response: str) -> dict[str, object]:
    try:
        result = json.loads(response)
    except json.JSONDecodeError as error:
        raise AndroidAuthorizationError(
            "Natywna usługa Google zwróciła nieprawidłową odpowiedź."
        ) from error
    if not isinstance(result, dict):
        raise AndroidAuthorizationError(
            "Natywna usługa Google zwróciła nieprawidłową odpowiedź."
        )
    return result
