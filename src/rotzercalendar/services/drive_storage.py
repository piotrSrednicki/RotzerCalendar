"""Google Drive API access and versioned cycle storage."""

from __future__ import annotations

import json
import math
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import cast
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from rotzercalendar.constants import FOLDER_NAME
from rotzercalendar.models.cycle import Cycle
from rotzercalendar.models.preferences import UserPreferences

API_BASE = "https://www.googleapis.com/drive/v3"
UPLOAD_BASE = "https://www.googleapis.com/upload/drive/v3"
INDEX_NAME = "index.json"
PREFERENCES_NAME = "settings.json"
_FOLDER_MIME_TYPE = "application/vnd.google-apps.folder"
_JSON_MIME_TYPE = "application/json"
_HTTP_NOT_FOUND = 404
_MAX_PARALLEL_CYCLE_DOWNLOADS = 8

Transport = Callable[[str, str, dict[str, str], bytes | None, float], bytes]


def _validate_access_token(access_token: object) -> None:
    """Validate a Google OAuth access token.

    Args:
        access_token (object): Access token to validate.

    Returns:
        None: No value is returned.

    Raises:
        ValueError: If the access token is blank or has surrounding whitespace.
    """
    if not isinstance(access_token, str) or not access_token.strip():
        raise ValueError("A Google Drive access token is required")
    if access_token != access_token.strip():
        raise ValueError(
            "A Google Drive access token cannot contain surrounding whitespace"
        )


class DriveStorageError(RuntimeError):
    """A user-actionable Google Drive storage failure."""


class GoogleDriveClient:
    """Small Drive v3 client using an OAuth access token per request."""

    def __init__(
        self, access_token: str, transport: Transport | None = None, timeout: float = 20
    ) -> None:
        """Initialize a Drive client.

        Args:
            access_token (str): OAuth access token used for the request.
            transport (Transport | None): Value used by  init  .
            timeout (float): Maximum time allowed for the request.

        Raises:
            ValueError: If a field value is invalid.
        """
        _validate_access_token(access_token)
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise ValueError("Google Drive timeout must be a positive finite number")
        self._access_token = access_token
        self._transport = transport or _http_transport
        self._timeout = timeout

    def set_access_token(self, access_token: str) -> None:
        """Replace an expired token with the latest token supplied by OAuth.

        Args:
            access_token (str): OAuth access token used for the request.

        Returns:
            None: No value is returned.
        """
        _validate_access_token(access_token)
        self._access_token = access_token

    def list_files(self, query: str, fields: str) -> list[dict[str, object]]:
        """List all files matching a Drive query.

        Args:
            query (str): Drive query used to select files.
            fields (str): Value used by list files.

        Returns:
            list[dict[str, object]]: Items produced by the operation.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        page_token: str | None = None
        files: list[dict[str, object]] = []
        while True:
            params = {
                "q": query,
                "fields": f"nextPageToken,files({fields})",
                "pageSize": "1000",
                "spaces": "drive",
            }
            if page_token:
                params["pageToken"] = page_token
            result = self._request("GET", f"{API_BASE}/files?{urlencode(params)}")
            page_files = result.get("files")
            if not isinstance(page_files, list):
                raise DriveStorageError("Google Drive returned an invalid file list")
            files.extend(item for item in page_files if isinstance(item, dict))
            next_token = result.get("nextPageToken")
            if not isinstance(next_token, str):
                return files
            page_token = next_token

    def download(self, file_id: str) -> bytes:
        """Download a Drive file's contents.

        Args:
            file_id (str): Google Drive file identifier.

        Returns:
            bytes: Encoded output produced by the operation.
        """
        url = f"{API_BASE}/files/{quote(file_id, safe='')}?alt=media"
        return self._request_bytes("GET", url)

    def create_file(
        self,
        name: str,
        mime_type: str,
        content: bytes | None = None,
        parent_id: str | None = None,
    ) -> dict[str, object]:
        """Create a Drive file with optional content and parent folder.

        Args:
            name (str): Name assigned to the Drive file.
            mime_type (str): MIME type assigned to the Drive file.
            content (bytes | None): Serialized content to parse or store.
            parent_id (str | None): Optional parent folder identifier.

        Returns:
            dict[str, object]: Mapping produced by the operation.
        """
        metadata: dict[str, object] = {"name": name, "mimeType": mime_type}
        if parent_id is not None:
            metadata["parents"] = [parent_id]
        if content is None:
            return self._request(
                "POST",
                f"{API_BASE}/files",
                json_body=metadata,
            )
        boundary = f"rotzercalendar-{uuid.uuid4().hex}"
        body = (
            (
                f"--{boundary}\r\n"
                "Content-Type: application/json; charset=UTF-8\r\n\r\n"
                f"{json.dumps(metadata, ensure_ascii=False)}\r\n"
                f"--{boundary}\r\n"
                f"Content-Type: {mime_type}\r\n\r\n"
            ).encode("utf-8")
            + content
            + f"\r\n--{boundary}--".encode("ascii")
        )
        return self._request(
            "POST",
            f"{UPLOAD_BASE}/files?uploadType=multipart",
            body=body,
            content_type=f"multipart/related; boundary={boundary}",
        )

    def delete_file(self, file_id: str) -> None:
        """Permanently delete a file the app is authorized to manage.

        Args:
            file_id (str): Google Drive file identifier.

        Returns:
            None: No value is returned.
        """
        self._request_bytes("DELETE", f"{API_BASE}/files/{quote(file_id, safe='')}")

    def update_file(self, file_id: str, content: bytes) -> dict[str, object]:
        """Replace a Drive file's contents.

        Args:
            file_id (str): Google Drive file identifier.
            content (bytes): Serialized content to parse or store.

        Returns:
            dict[str, object]: Mapping produced by the operation.
        """
        return self._request(
            "PATCH",
            f"{UPLOAD_BASE}/files/{quote(file_id, safe='')}?uploadType=media",
            body=content,
            content_type=_JSON_MIME_TYPE,
        )

    def _request(
        self,
        method: str,
        url: str,
        json_body: dict[str, object] | None = None,
        body: bytes | None = None,
        content_type: str = "application/json",
    ) -> dict[str, object]:
        """Perform the request operation.

        Args:
            method (str): HTTP method used for the request.
            url (str): URL targeted by the request.
            json_body (dict[str, object] | None): Value used by request.
            body (bytes | None): Optional request body sent with the request.
            content_type (str): Value used by request.

        Returns:
            dict[str, object]: Mapping produced by the operation.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        if json_body is not None:
            body = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
        response = self._request_bytes(method, url, body, content_type)
        try:
            result = json.loads(response)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise DriveStorageError("Google Drive returned invalid JSON") from error
        if not isinstance(result, dict):
            raise DriveStorageError("Google Drive returned an unexpected response")
        return result

    def _request_bytes(
        self,
        method: str,
        url: str,
        body: bytes | None = None,
        content_type: str = _JSON_MIME_TYPE,
    ) -> bytes:
        """Perform the request bytes operation.

        Args:
            method (str): HTTP method used for the request.
            url (str): URL targeted by the request.
            body (bytes | None): Optional request body sent with the request.
            content_type (str): Value used by request bytes.

        Returns:
            bytes: Encoded output produced by the operation.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Accept": "application/json",
            "Content-Type": content_type,
        }
        try:
            return self._transport(method, url, headers, body, self._timeout)
        except HTTPError as error:
            if error.code in (401, 403):
                raise DriveStorageError(
                    "Google Drive authorization failed. Reconnect your Google account "
                    "and check Drive permissions."
                ) from error
            if error.code == _HTTP_NOT_FOUND:
                raise DriveStorageError(
                    "A file required by the app was not found in Google Drive."
                ) from error
            raise DriveStorageError(
                f"Google Drive request failed (HTTP {error.code}). Please retry."
            ) from error
        except (TimeoutError, URLError, OSError) as error:
            raise DriveStorageError(
                "Google Drive could not be reached. Check your internet connection "
                "and retry."
            ) from error


@dataclass(slots=True)
class GoogleDriveStorage:
    """Persist cycle JSON and a lightweight index in the user's Drive folder.

    Attributes:
        client (GoogleDriveClient): Google Drive client used by this storage
            instance.
    """

    client: GoogleDriveClient
    _folder_id: str | None = field(default=None, init=False)
    _index_id: str | None = field(default=None, init=False)
    _preferences_id: str | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        """Initialize validated instance state.

        Returns:
            None: No value is returned.
        """
        self._folder_id = None
        self._index_id = None
        self._preferences_id = None

    def list_cycles(self) -> list[Cycle]:
        """Load and validate cycles referenced by the Drive index.

        Returns:
            list[Cycle]: Items produced by the operation.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        folder_id = self._ensure_folder()
        index = self._get_index(folder_id)
        indexed_cycles = index["cycles"]
        if not isinstance(indexed_cycles, list):
            raise DriveStorageError("The Drive index contains invalid cycle data")
        indexed_entries: list[tuple[str, str]] = []
        for item in indexed_cycles:
            if not isinstance(item, dict):
                raise DriveStorageError(
                    "The Drive index contains an invalid cycle entry"
                )
            cycle_id = item.get("cycle_id")
            file_id = item.get("file_id")
            if not isinstance(cycle_id, str) or not isinstance(file_id, str):
                raise DriveStorageError(
                    "The Drive index contains an invalid cycle entry"
                )
            indexed_entries.append((cycle_id, file_id))
        if len(indexed_entries) == 1:
            cycles = [self._download_indexed_cycle(indexed_entries[0])]
        elif indexed_entries:
            with ThreadPoolExecutor(
                max_workers=min(len(indexed_entries), _MAX_PARALLEL_CYCLE_DOWNLOADS)
            ) as executor:
                cycles = list(
                    executor.map(self._download_indexed_cycle, indexed_entries)
                )
        else:
            cycles = []
        return sorted(cycles, key=lambda cycle: cycle.start_date)

    def _download_indexed_cycle(self, entry: tuple[str, str]) -> Cycle:
        """Download and validate one cycle referenced by the Drive index.

        Args:
            entry (tuple[str, str]): Expected cycle ID and corresponding Drive file ID.

        Returns:
            Cycle: Validated cycle read from Google Drive.

        Raises:
            DriveStorageError: If the file is unreadable or disagrees with the index.
        """
        cycle_id, file_id = entry
        try:
            cycle = Cycle.from_json(self.client.download(file_id).decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as error:
            raise DriveStorageError(
                f"Cycle {cycle_id} contains invalid or unsupported data."
            ) from error
        if cycle.cycle_id != cycle_id:
            raise DriveStorageError(
                f"Cycle {cycle_id} does not match its Drive index entry."
            )
        return cycle

    def save_cycle(self, cycle: Cycle) -> None:
        """Create or update a cycle file and its index entry.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.

        Returns:
            None: No value is returned.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        folder_id = self._ensure_folder()
        index = self._get_index(folder_id)
        indexed_cycles = index["cycles"]
        if not isinstance(indexed_cycles, list):
            raise DriveStorageError("The Drive index contains invalid cycle data")
        file_name = f"cycle_{cycle.cycle_id}.json"
        existing = next(
            (
                item
                for item in indexed_cycles
                if isinstance(item, dict) and item.get("cycle_id") == cycle.cycle_id
            ),
            None,
        )
        if existing is not None:
            file_id = existing.get("file_id")
            if not isinstance(file_id, str):
                raise DriveStorageError("The Drive index contains an invalid file ID")
            self.client.update_file(file_id, cycle.to_json().encode("utf-8"))
        else:
            created = self.client.create_file(
                file_name,
                _JSON_MIME_TYPE,
                cycle.to_json().encode("utf-8"),
                folder_id,
            )
            file_id = created.get("id")
            if not isinstance(file_id, str):
                raise DriveStorageError("Google Drive did not return the cycle file ID")
            indexed_cycles.append(
                {
                    "cycle_id": cycle.cycle_id,
                    "file_id": file_id,
                    "start_date": cycle.start_date.isoformat(),
                }
            )
        self._save_index(folder_id, index)

    def delete_cycle(self, cycle_id: str) -> None:
        """Permanently delete one cycle file and remove its index entry.

        Args:
            cycle_id (str): Value used by delete cycle.

        Returns:
            None: No value is returned.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        folder_id = self._ensure_folder()
        index = self._get_index(folder_id)
        indexed_cycles = index["cycles"]
        if not isinstance(indexed_cycles, list):
            raise DriveStorageError("The Drive index contains invalid cycle data")
        matches = [
            item
            for item in indexed_cycles
            if isinstance(item, dict) and item.get("cycle_id") == cycle_id
        ]
        if len(matches) != 1:
            raise DriveStorageError(f"Cycle {cycle_id} was not found in Google Drive.")
        file_id = matches[0].get("file_id")
        if not isinstance(file_id, str):
            raise DriveStorageError("The Drive index contains an invalid file ID")

        original_cycles = indexed_cycles.copy()
        index["cycles"] = [
            item
            for item in indexed_cycles
            if not (isinstance(item, dict) and item.get("cycle_id") == cycle_id)
        ]
        self._save_index(folder_id, index)
        try:
            self.client.delete_file(file_id)
        except DriveStorageError as error:
            index["cycles"] = original_cycles
            try:
                self._save_index(folder_id, index)
            except DriveStorageError as rollback_error:
                self._clear_cached_file_ids()
                raise DriveStorageError(
                    f"Could not delete cycle {cycle_id}; restoring its Drive index "
                    f"entry also failed. Original error: {error}. "
                    f"Index recovery error: {rollback_error}."
                ) from rollback_error
            raise DriveStorageError(
                f"Cycle {cycle_id} was not deleted from Google Drive. {error}"
            ) from error

    def save_export(self, filename: str, mime_type: str, content: bytes) -> None:
        """Upload an export into the app's Drive folder.

        Args:
            filename (str): Filename checked for application ownership.
            mime_type (str): MIME type assigned to the Drive file.
            content (bytes): Serialized content to parse or store.

        Returns:
            None: No value is returned.
        """
        self.client.create_file(filename, mime_type, content, self._ensure_folder())

    def delete_app_data(self) -> int:
        """Delete app-managed files and remove the folder when it is empty.

        Returns:
            int: Value produced by delete app data.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        folders = self.client.list_files(
            "name = 'Karta_Rotzera_NPR' and "
            "mimeType = 'application/vnd.google-apps.folder' and trashed = false",
            "id,name",
        )
        if not folders:
            self._clear_cached_file_ids()
            return 0
        folder_id = folders[0].get("id")
        if not isinstance(folder_id, str):
            raise DriveStorageError("Google Drive returned an invalid folder ID")

        children = self.client.list_files(
            f"'{folder_id}' in parents and trashed = false",
            "id,name",
        )
        app_file_ids: list[str] = []
        for item in children:
            file_id = item.get("id")
            filename = item.get("name")
            if (
                isinstance(file_id, str)
                and isinstance(filename, str)
                and _is_app_managed_filename(filename)
            ):
                app_file_ids.append(file_id)
        deleted_count = 0
        try:
            for file_id in app_file_ids:
                self.client.delete_file(file_id)
                deleted_count += 1
            remaining_files = self.client.list_files(
                f"'{folder_id}' in parents and trashed = false",
                "id,name",
            )
            if not remaining_files:
                self.client.delete_file(folder_id)
        except DriveStorageError as error:
            self._clear_cached_file_ids()
            raise DriveStorageError(
                "Could not finish deleting app data from Google Drive. Some files "
                "may already have been deleted; check the app folder and retry."
            ) from error

        self._clear_cached_file_ids()
        return deleted_count

    def load_preferences(self) -> UserPreferences:
        """Load preferences from Drive, or return defaults if none are saved.

        Returns:
            UserPreferences: Value produced by load preferences.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        folder_id = self._ensure_folder()
        preferences_id = self._find_preferences_file(folder_id)
        if preferences_id is None:
            return UserPreferences()
        try:
            content = self.client.download(preferences_id).decode("utf-8")
            return UserPreferences.from_json(content)
        except (UnicodeDecodeError, ValueError) as error:
            raise DriveStorageError(
                "The Google Drive settings file is unreadable or unsupported."
            ) from error

    def save_preferences(self, preferences: UserPreferences) -> None:
        """Create or update the settings JSON file in the user's Drive folder.

        Args:
            preferences (UserPreferences): Value used by save preferences.

        Returns:
            None: No value is returned.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        folder_id = self._ensure_folder()
        content = preferences.to_json().encode("utf-8")
        preferences_id = self._find_preferences_file(folder_id)
        if preferences_id is None:
            created = self.client.create_file(
                PREFERENCES_NAME,
                _JSON_MIME_TYPE,
                content,
                folder_id,
            )
            created_id = created.get("id")
            if not isinstance(created_id, str):
                raise DriveStorageError(
                    "Google Drive did not return the settings file ID"
                )
            self._preferences_id = created_id
            return
        self.client.update_file(preferences_id, content)

    def _find_preferences_file(self, folder_id: str) -> str | None:
        """Perform the find preferences file operation.

        Args:
            folder_id (str): Google Drive folder identifier.

        Returns:
            str | None: str value, or None when unavailable.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        if self._preferences_id is not None:
            return self._preferences_id
        files = self.client.list_files(
            f"'{folder_id}' in parents and name = '{PREFERENCES_NAME}' "
            "and trashed = false",
            "id,name",
        )
        if not files:
            return None
        preferences_id = files[0].get("id")
        if not isinstance(preferences_id, str):
            raise DriveStorageError("Google Drive returned an invalid settings file ID")
        self._preferences_id = preferences_id
        return preferences_id

    def _ensure_folder(self) -> str:
        """Perform the ensure folder operation.

        Returns:
            str: Text value produced by the operation.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        if self._folder_id is not None:
            return self._folder_id
        files = self.client.list_files(
            "name = 'Karta_Rotzera_NPR' and "
            "mimeType = 'application/vnd.google-apps.folder' and trashed = false",
            "id,name",
        )
        if files:
            folder_id = files[0].get("id")
            if not isinstance(folder_id, str):
                raise DriveStorageError("Google Drive returned an invalid folder ID")
            self._folder_id = folder_id
            return folder_id
        created = self.client.create_file(FOLDER_NAME, _FOLDER_MIME_TYPE)
        folder_id = created.get("id")
        if not isinstance(folder_id, str):
            raise DriveStorageError("Google Drive did not return the app folder ID")
        self._folder_id = folder_id
        return folder_id

    def _clear_cached_file_ids(self) -> None:
        """Perform the clear cached file ids operation.

        Returns:
            None: No value is returned.
        """
        self._folder_id = None
        self._index_id = None
        self._preferences_id = None

    def _get_index(self, folder_id: str) -> dict[str, object]:
        """Perform the get index operation.

        Args:
            folder_id (str): Google Drive folder identifier.

        Returns:
            dict[str, object]: Mapping produced by the operation.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        if self._index_id is not None:
            content = self.client.download(self._index_id)
            return _parse_index(content)
        files = self.client.list_files(
            f"'{folder_id}' in parents and name = 'index.json' and trashed = false",
            "id,name",
        )
        if not files:
            index = self._rebuild_index(folder_id)
            created = self.client.create_file(
                INDEX_NAME,
                _JSON_MIME_TYPE,
                _encode_index(index),
                folder_id,
            )
            index_id = created.get("id")
            if not isinstance(index_id, str):
                raise DriveStorageError("Google Drive did not return the index file ID")
            self._index_id = index_id
            return index
        index_id = files[0].get("id")
        if not isinstance(index_id, str):
            raise DriveStorageError("Google Drive returned an invalid index file ID")
        self._index_id = index_id
        return _parse_index(self.client.download(index_id))

    def _rebuild_index(self, folder_id: str) -> dict[str, object]:
        """Perform the rebuild index operation.

        Args:
            folder_id (str): Google Drive folder identifier.

        Returns:
            dict[str, object]: Mapping produced by the operation.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        files = self.client.list_files(
            f"'{folder_id}' in parents and name contains 'cycle_' and trashed = false",
            "id,name",
        )
        indexed_cycles: list[dict[str, str]] = []
        for item in files:
            name = item.get("name")
            if not isinstance(name, str) or not (
                name.startswith("cycle_") and name.endswith(".json")
            ):
                continue
            file_id = item.get("id")
            if not isinstance(file_id, str):
                raise DriveStorageError(
                    "Google Drive returned a cycle file without a valid ID."
                )
            try:
                cycle = Cycle.from_json(self.client.download(file_id).decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as error:
                raise DriveStorageError(
                    f"Existing Drive cycle file {name} is unreadable; "
                    "the index was not recreated."
                ) from error
            indexed_cycles.append(
                {
                    "cycle_id": cycle.cycle_id,
                    "file_id": file_id,
                    "start_date": cycle.start_date.isoformat(),
                }
            )
        return {"schema_version": 1, "cycles": indexed_cycles}

    def _save_index(self, folder_id: str, index: dict[str, object]) -> None:
        """Perform the save index operation.

        Args:
            folder_id (str): Google Drive folder identifier.
            index (dict[str, object]): Value used by save index.

        Returns:
            None: No value is returned.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        if self._index_id is None:
            self._get_index(folder_id)
        if self._index_id is None:
            raise DriveStorageError("The Drive index could not be initialized")
        self.client.update_file(self._index_id, _encode_index(index))


def _parse_index(content: bytes) -> dict[str, object]:
    """Perform the parse index operation.

    Args:
        content (bytes): Serialized content to parse or store.

    Returns:
        dict[str, object]: Mapping produced by the operation.

    Raises:
        DriveStorageError: If the Drive operation fails.
    """
    try:
        index = json.loads(content)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise DriveStorageError(
            "The Google Drive index is unreadable. No data was changed."
        ) from error
    if (
        not isinstance(index, dict)
        or index.get("schema_version") != 1
        or not isinstance(index.get("cycles"), list)
    ):
        raise DriveStorageError(
            "The Google Drive index has an unsupported format. No data was changed."
        )
    return index


def _encode_index(index: dict[str, object]) -> bytes:
    """Perform the encode index operation.

    Args:
        index (dict[str, object]): Value used by encode index.

    Returns:
        bytes: Encoded output produced by the operation.
    """
    return json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _is_app_managed_filename(filename: str) -> bool:
    """Perform the is app managed filename operation.

    Args:
        filename (str): Filename checked for application ownership.

    Returns:
        bool: Whether the requested condition is satisfied.
    """
    if filename in {INDEX_NAME, PREFERENCES_NAME}:
        return True
    if filename.startswith("cycle_") and filename.endswith(".json"):
        return True
    if filename in {"wszystkie_cykle.png", "wszystkie_cykle.pdf"}:
        return True
    return filename.startswith("cykl_") and filename.endswith((".png", ".pdf"))


def _http_transport(
    method: str,
    url: str,
    headers: dict[str, str],
    body: bytes | None,
    timeout: float,
) -> bytes:
    """Perform the http transport operation.

    Args:
        method (str): HTTP method used for the request.
        url (str): URL targeted by the request.
        headers (dict[str, str]): HTTP headers sent with the request.
        body (bytes | None): Optional request body sent with the request.
        timeout (float): Maximum time allowed for the request.

    Returns:
        bytes: Encoded output produced by the operation.
    """
    request = Request(url, data=body, headers=headers, method=method)
    with urlopen(request, timeout=timeout) as response:
        return cast(bytes, response.read())
