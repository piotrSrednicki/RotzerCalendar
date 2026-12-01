"""Native Android Google Drive authorization bridge."""

from __future__ import annotations

import asyncio
import json
from importlib import import_module
from time import monotonic
from types import ModuleType

_PLUGIN_CLASS = "com.rotzercalendar.driveauth.RotzerDriveAuthPlugin"
_AUTH_TIMEOUT_SECONDS = 180.0
_POLL_INTERVAL_SECONDS = 0.25


class AndroidAuthorizationError(RuntimeError):
    """A user-actionable Android Google authorization failure."""


def _native_exception_types(jnius: ModuleType) -> tuple[type[BaseException], ...]:
    """Perform the native exception types operation.

    Args:
        jnius (ModuleType): Value used by native exception types.

    Returns:
        tuple[type[BaseException], ...]: Values produced by the operation.
    """
    java_exception = getattr(jnius, "JavaException", None)
    java_exception_type = (
        java_exception if isinstance(java_exception, type) else RuntimeError
    )
    return (java_exception_type, RuntimeError, AttributeError)


async def authorize_drive_access() -> str:
    """Request a Drive access token through Google's native Android API.

    Returns:
        str: Text value produced by the operation.

    Raises:
        AndroidAuthorizationError: If Android authorization cannot be completed.
    """
    try:
        jnius = import_module("jnius")
    except ImportError as error:
        raise AndroidAuthorizationError(
            "Natywne logowanie Google jest dostępne tylko w aplikacji Android."
        ) from error

    native_errors = _native_exception_types(jnius)
    try:
        plugin = jnius.autoclass(_PLUGIN_CLASS)
        start_result = str(plugin.beginAuthorization())
    except native_errors as error:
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
        except native_errors as error:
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
    """Perform the read access token operation.

    Args:
        response (str): Raw response returned by the fake transport.

    Returns:
        str | None: str value, or None when unavailable.

    Raises:
        AndroidAuthorizationError: If Android authorization cannot be completed.
    """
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
    """Perform the is authorization error operation.

    Args:
        response (str): Raw response returned by the fake transport.

    Returns:
        bool: Whether the requested condition is satisfied.
    """
    return _parse_response(response).get("status") == "error"


def _read_error_message(response: str) -> str:
    """Perform the read error message operation.

    Args:
        response (str): Raw response returned by the fake transport.

    Returns:
        str: Text value produced by the operation.
    """
    result = _parse_response(response)
    message = result.get("message")
    if isinstance(message, str) and message:
        return message
    return "Nie udało się uzyskać dostępu do Google Drive."


def _parse_response(response: str) -> dict[str, object]:
    """Perform the parse response operation.

    Args:
        response (str): Raw response returned by the fake transport.

    Returns:
        dict[str, object]: Mapping produced by the operation.

    Raises:
        AndroidAuthorizationError: If Android authorization cannot be completed.
    """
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
