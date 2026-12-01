"""Tests for test drive storage."""

import json
from datetime import date
from typing import cast
from urllib.error import HTTPError, URLError
from urllib.request import Request

import pytest

from rotzercalendar.models.cycle import Cycle
from rotzercalendar.models.preferences import UserPreferences
from rotzercalendar.services.drive_storage import (
    DriveStorageError,
    GoogleDriveClient,
    GoogleDriveStorage,
    _http_transport,
    _is_app_managed_filename,
    _parse_index,
)

_APP_MANAGED_FILE_COUNT = 4
_CYCLE_STORAGE_FILE_COUNT = 2
_ROLLBACK_ATTEMPTS = 2
_TEST_TIMEOUT = 3.5


class MemoryDrive:
    """Provide the Memory Drive test fixture."""

    def __init__(self) -> None:
        """Initialize the instance."""
        self.files: dict[str, dict[str, object]] = {}
        self.contents: dict[str, bytes] = {}
        self._next_id = 1

    def list_files(self, query: str, fields: str) -> list[dict[str, object]]:
        """Perform the list files operation."""
        del fields
        return [
            {"id": file_id, "name": item["name"]}
            for file_id, item in self.files.items()
            if not item.get("trashed", False) and _matches(item, query)
        ]

    def delete_file(self, file_id: str) -> None:
        """Perform the delete file operation."""
        self.files.pop(file_id)
        self.contents.pop(file_id, None)

    def create_file(
        self,
        name: str,
        mime_type: str,
        content: bytes | None = None,
        parent_id: str | None = None,
    ) -> dict[str, object]:
        """Perform the create file operation."""
        file_id = str(self._next_id)
        self._next_id += 1
        self.files[file_id] = {
            "name": name,
            "mimeType": mime_type,
            "parent": parent_id,
        }
        if content is not None:
            self.contents[file_id] = content
        return {"id": file_id}

    def download(self, file_id: str) -> bytes:
        """Perform the download operation."""
        return self.contents[file_id]

    def update_file(self, file_id: str, content: bytes) -> dict[str, object]:
        """Perform the update file operation."""
        self.contents[file_id] = content
        return {"id": file_id}


def _matches(item: dict[str, object], query: str) -> bool:
    """Perform the matches operation."""
    if "mimeType = 'application/vnd.google-apps.folder'" in query:
        matches = item.get("mimeType") == "application/vnd.google-apps.folder"
    elif "name = 'index.json'" in query:
        matches = item.get("name") == "index.json" and item.get("parent") in query
    elif "name = 'settings.json'" in query:
        matches = item.get("name") == "settings.json" and item.get("parent") in query
    elif "name contains 'cycle_'" in query:
        matches = (
            str(item.get("name", "")).startswith("cycle_")
            and item.get("parent") in query
        )
    elif "name = 'Karta_Rotzera_NPR'" in query:
        matches = item.get("name") == "Karta_Rotzera_NPR"
    elif " in parents and trashed = false" in query:
        parent_id = query.split("'", 2)[1]
        matches = item.get("parent") == parent_id
    else:
        matches = False
    return matches


def test_drive_storage_creates_folder_index_and_cycle_file() -> None:
    """Test drive storage creates folder index and cycle file."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    cycle = Cycle("cycle-1", date(2026, 1, 1))

    storage.save_cycle(cycle)

    assert storage.list_cycles() == [cycle]
    assert {item["name"] for item in drive.files.values()} == {
        "Karta_Rotzera_NPR",
        "index.json",
        "cycle_cycle-1.json",
    }


def test_drive_storage_updates_existing_cycle_without_duplicate_index_entry() -> None:
    """Test drive storage updates existing cycle without duplicate index entry."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    initial = Cycle("cycle-1", date(2026, 1, 1))
    updated = Cycle("cycle-1", date(2026, 1, 1), notes="updated")

    storage.save_cycle(initial)
    storage.save_cycle(updated)

    assert storage.list_cycles() == [updated]
    cycle_files = [
        item for item in drive.files.values() if str(item["name"]).startswith("cycle_")
    ]
    assert len(cycle_files) == 1
    index = json.loads(
        drive.contents[
            next(
                file_id
                for file_id, item in drive.files.items()
                if item["name"] == "index.json"
            )
        ]
    )
    assert len(index["cycles"]) == 1


def test_drive_storage_deletes_cycle_file_and_index_entry() -> None:
    """Test drive storage deletes cycle file and index entry."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    first = Cycle("1", date(2026, 1, 1))
    second = Cycle("2", date(2026, 2, 1))
    storage.save_cycle(first)
    storage.save_cycle(second)

    storage.delete_cycle(first.cycle_id)

    assert storage.list_cycles() == [second]
    assert "cycle_1.json" not in {item["name"] for item in drive.files.values()}
    index_id = next(
        file_id for file_id, item in drive.files.items() if item["name"] == "index.json"
    )
    index = json.loads(drive.contents[index_id])
    assert [item["cycle_id"] for item in index["cycles"]] == ["2"]


def test_drive_storage_restores_index_when_cycle_file_deletion_fails() -> None:
    """Test drive storage restores index when cycle file deletion fails."""

    class FailingCycleDeleteDrive(MemoryDrive):
        """Provide the Failing Cycle Delete Drive test fixture."""

        def delete_file(self, file_id: str) -> None:
            """Perform the delete file operation."""
            if self.files[file_id]["name"] == "cycle_1.json":
                raise DriveStorageError("permission denied")
            super().delete_file(file_id)

    drive = FailingCycleDeleteDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    cycle = Cycle("1", date(2026, 1, 1))
    storage.save_cycle(cycle)

    with pytest.raises(DriveStorageError, match="was not deleted"):
        storage.delete_cycle(cycle.cycle_id)

    assert storage.list_cycles() == [cycle]


def test_drive_storage_rebuilds_missing_index_from_saved_cycles() -> None:
    """Test drive storage rebuilds missing index from saved cycles."""
    drive = MemoryDrive()
    initial_storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    cycle = Cycle("cycle-1", date(2026, 1, 1))
    initial_storage.save_cycle(cycle)
    index_id = next(
        file_id for file_id, item in drive.files.items() if item["name"] == "index.json"
    )
    del drive.files[index_id]
    del drive.contents[index_id]

    restored_storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))

    assert restored_storage.list_cycles() == [cycle]
    restored_index = next(
        file_id for file_id, item in drive.files.items() if item["name"] == "index.json"
    )
    assert json.loads(drive.contents[restored_index])["cycles"] == [
        {
            "cycle_id": cycle.cycle_id,
            "file_id": next(
                file_id
                for file_id, item in drive.files.items()
                if item["name"] == "cycle_cycle-1.json"
            ),
            "start_date": cycle.start_date.isoformat(),
        }
    ]


def test_drive_storage_does_not_recreate_index_from_invalid_cycle_file() -> None:
    """Test drive storage does not recreate index from invalid cycle file."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_cycle(Cycle("cycle-1", date(2026, 1, 1)))
    index_id = next(
        file_id for file_id, item in drive.files.items() if item["name"] == "index.json"
    )
    del drive.files[index_id]
    del drive.contents[index_id]
    cycle_id = next(
        file_id
        for file_id, item in drive.files.items()
        if item["name"] == "cycle_cycle-1.json"
    )
    drive.contents[cycle_id] = b"{broken"

    with pytest.raises(DriveStorageError, match="index was not recreated"):
        GoogleDriveStorage(cast(GoogleDriveClient, drive)).list_cycles()

    assert "index.json" not in {item["name"] for item in drive.files.values()}


def test_drive_storage_rejects_invalid_json_in_indexed_cycle_file() -> None:
    """Test drive storage rejects invalid json in indexed cycle file."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_cycle(Cycle("1", date(2026, 1, 1)))
    cycle_id = next(
        file_id
        for file_id, item in drive.files.items()
        if item["name"] == "cycle_1.json"
    )
    drive.contents[cycle_id] = b"{broken"

    with pytest.raises(DriveStorageError, match="contains invalid or unsupported data"):
        storage.list_cycles()


def test_drive_storage_refuses_to_replace_malformed_index() -> None:
    """Test drive storage refuses to replace malformed index."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_cycle(Cycle("cycle-1", date(2026, 1, 1)))
    index_file_id = next(
        file_id for file_id, item in drive.files.items() if item["name"] == "index.json"
    )
    drive.contents[index_file_id] = b"{broken"

    with pytest.raises(DriveStorageError, match="index is unreadable"):
        storage.save_cycle(Cycle("cycle-2", date(2026, 2, 1)))

    assert "cycle_cycle-2.json" not in {item["name"] for item in drive.files.values()}


def test_drive_storage_rejects_unsupported_index_version() -> None:
    """Test drive storage rejects unsupported index version."""
    with pytest.raises(DriveStorageError, match="unsupported format"):
        _parse_index(b'{"schema_version":2,"cycles":[]}')


def test_drive_storage_loads_defaults_and_roundtrips_preferences() -> None:
    """Test drive storage loads defaults and roundtrips preferences."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    defaults = storage.load_preferences()
    saved = UserPreferences.from_json(
        '{"schema_version":1,"default_measurement_time":"07:15",'
        '"default_temperature_site":"vagina"}'
    )

    storage.save_preferences(saved)
    restored = GoogleDriveStorage(cast(GoogleDriveClient, drive)).load_preferences()

    assert defaults == UserPreferences()
    assert restored == saved
    assert [item["name"] for item in drive.files.values()].count("settings.json") == 1


def test_drive_storage_reports_invalid_saved_preferences() -> None:
    """Test drive storage reports invalid saved preferences."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_preferences(UserPreferences())
    settings_id = next(
        file_id
        for file_id, item in drive.files.items()
        if item["name"] == "settings.json"
    )
    drive.contents[settings_id] = b"{broken"

    with pytest.raises(DriveStorageError, match="settings file is unreadable"):
        GoogleDriveStorage(cast(GoogleDriveClient, drive)).load_preferences()


def test_drive_storage_deletes_app_files_but_keeps_unrecognized_user_files() -> None:
    """Test drive storage deletes app files but keeps unrecognized user files."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_cycle(Cycle("1", date(2026, 1, 1)))
    storage.save_preferences(UserPreferences())
    storage.save_export("cykl_1.pdf", "application/pdf", b"pdf")
    folder_id = next(
        file_id
        for file_id, item in drive.files.items()
        if item["name"] == "Karta_Rotzera_NPR"
    )
    drive.create_file("personal-note.txt", "text/plain", b"keep", folder_id)

    deleted_count = storage.delete_app_data()

    assert deleted_count == _APP_MANAGED_FILE_COUNT
    assert {item["name"] for item in drive.files.values()} == {
        "Karta_Rotzera_NPR",
        "personal-note.txt",
    }


def test_drive_storage_deletes_empty_app_folder_and_reports_missing_folder() -> None:
    """Test drive storage deletes empty app folder and reports missing folder."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_cycle(Cycle("1", date(2026, 1, 1)))

    assert storage.delete_app_data() == _CYCLE_STORAGE_FILE_COUNT
    assert not drive.files
    assert storage.delete_app_data() == 0
    assert not drive.files


def test_drive_storage_reports_partial_delete_failure() -> None:
    """Test drive storage reports partial delete failure."""

    class FailingDeleteDrive(MemoryDrive):
        """Provide the Failing Delete Drive test fixture."""

        def delete_file(self, file_id: str) -> None:
            """Perform the delete file operation."""
            if file_id == "3":
                raise DriveStorageError("permission denied")
            super().delete_file(file_id)

    drive = FailingDeleteDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_cycle(Cycle("1", date(2026, 1, 1)))

    with pytest.raises(DriveStorageError, match="Some files may already have"):
        storage.delete_app_data()

    assert {item["name"] for item in drive.files.values()} == {
        "Karta_Rotzera_NPR",
        "cycle_1.json",
    }


def test_drive_client_deletes_file_without_json_response() -> None:
    """Test drive client deletes file without json response."""
    requests: list[tuple[str, str]] = []

    def transport(
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
        timeout: float,
    ) -> bytes:
        """Perform the transport operation."""
        del headers, body, timeout
        requests.append((method, url))
        return b""

    client = GoogleDriveClient("test-access-token", transport=transport)

    client.delete_file("file/id")

    assert requests == [
        ("DELETE", "https://www.googleapis.com/drive/v3/files/file%2Fid")
    ]


def test_drive_client_validates_tokens_and_supports_paged_requests() -> None:
    """Test drive client validates tokens and supports paged requests."""
    with pytest.raises(ValueError, match="access token"):
        GoogleDriveClient("")

    responses = iter(
        [
            b'{"files":[{"id":"one"},false],"nextPageToken":"next"}',
            b'{"files":[{"id":"two"}]}',
            b'{"id":"created"}',
            b'{"id":"uploaded"}',
            b'{"id":"updated"}',
        ]
    )
    requests: list[tuple[str, str, dict[str, str], bytes | None]] = []

    def transport(
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
        timeout: float,
    ) -> bytes:
        """Perform the transport operation."""
        del timeout
        requests.append((method, url, headers, body))
        return next(responses)

    client = GoogleDriveClient("initial-token", transport=transport)
    with pytest.raises(ValueError, match="access token"):
        client.set_access_token("")
    client.set_access_token("refreshed-token")

    assert client.list_files("trashed = false", "id") == [{"id": "one"}, {"id": "two"}]
    client.create_file("folder", "folder/type")
    client.create_file("file.json", "application/json", b"{}", "parent")
    client.update_file("file/id", b"updated")

    assert "pageToken=next" in requests[1][1]
    assert b'"parents": ["parent"]' in (requests[3][3] or b"")
    assert requests[4][0] == "PATCH"


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (b"{broken", "invalid JSON"),
        (b"\xff", "invalid JSON"),
        (b"[]", "unexpected response"),
    ],
)
def test_drive_client_rejects_malformed_json_response(
    response: bytes,
    message: str,
) -> None:
    """Test drive client rejects malformed json response."""
    client = GoogleDriveClient("token", transport=lambda *_: response)

    with pytest.raises(DriveStorageError, match=message):
        client._request("GET", "https://drive.test")


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (HTTPError("url", 401, "unauthorized", {}, None), "authorization failed"),
        (HTTPError("url", 403, "forbidden", {}, None), "authorization failed"),
        (HTTPError("url", 404, "missing", {}, None), "was not found"),
        (HTTPError("url", 503, "unavailable", {}, None), "HTTP 503"),
        (TimeoutError("timeout"), "could not be reached"),
        (URLError("offline"), "could not be reached"),
        (OSError("offline"), "could not be reached"),
    ],
)
def test_drive_client_converts_transport_failures(
    error: Exception,
    message: str,
) -> None:
    """Test drive client converts transport failures."""

    def fail(*_: object) -> bytes:
        """Perform the fail operation."""
        raise error

    client = GoogleDriveClient("token", transport=fail)

    with pytest.raises(DriveStorageError, match=message):
        client.download("file")


def test_drive_client_rejects_invalid_file_listing() -> None:
    """Test drive client rejects invalid file listing."""
    client = GoogleDriveClient("token", transport=lambda *_: b'{"files":null}')

    with pytest.raises(DriveStorageError, match="invalid file list"):
        client.list_files("", "id")


def test_drive_storage_rejects_invalid_cycle_index_entries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage rejects invalid cycle index entries."""
    cases = [
        ({"schema_version": 1, "cycles": "invalid"}, "invalid cycle data"),
        ({"schema_version": 1, "cycles": [None]}, "invalid cycle entry"),
        (
            {"schema_version": 1, "cycles": [{"cycle_id": 1, "file_id": "id"}]},
            "invalid cycle entry",
        ),
    ]
    for index, message in cases:
        drive = MemoryDrive()
        storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
        monkeypatch.setattr(
            GoogleDriveStorage, "_get_index", lambda _self, _, index=index: index
        )

        with pytest.raises(DriveStorageError, match=message):
            storage.list_cycles()


def test_drive_storage_rejects_cycle_data_that_does_not_match_index() -> None:
    """Test drive storage rejects cycle data that does not match index."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_cycle(Cycle("1", date(2026, 1, 1)))
    index_id = next(
        file_id for file_id, item in drive.files.items() if item["name"] == "index.json"
    )
    index = json.loads(drive.contents[index_id])
    index["cycles"][0]["cycle_id"] = "other"
    drive.contents[index_id] = json.dumps(index).encode()

    with pytest.raises(DriveStorageError, match="does not match"):
        GoogleDriveStorage(cast(GoogleDriveClient, drive)).list_cycles()


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("index.json", True),
        ("settings.json", True),
        ("cycle_2.json", True),
        ("wszystkie_cykle.png", True),
        ("wszystkie_cykle.pdf", True),
        ("cykl_2.png", True),
        ("cykl_2.pdf", True),
        ("cykl_2.txt", False),
        ("notes.txt", False),
    ],
)
def test_drive_managed_filename_classification(filename: str, expected: bool) -> None:
    """Test drive managed filename classification."""
    assert _is_app_managed_filename(filename) is expected


def test_drive_http_transport_builds_and_reads_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive http transport builds and reads request."""

    class Response:
        """Provide the Response test fixture."""

        def __enter__(self) -> "Response":
            """Perform the enter operation."""
            return self

        def __exit__(self, *_: object) -> None:
            """Perform the exit operation."""
            return

        def read(self) -> bytes:
            """Perform the read operation."""
            return b"response"

    requests: list[tuple[object, float]] = []

    def fake_urlopen(request: object, timeout: float) -> Response:
        """Perform the fake urlopen operation."""
        requests.append((request, timeout))
        return Response()

    monkeypatch.setattr("rotzercalendar.services.drive_storage.urlopen", fake_urlopen)

    assert (
        _http_transport(
            "PATCH",
            "https://drive.test/files/1",
            {"X-Test": "yes"},
            b"payload",
            _TEST_TIMEOUT,
        )
        == b"response"
    )
    request, timeout = requests[0]
    assert isinstance(request, Request)
    assert request.full_url == "https://drive.test/files/1"
    assert request.data == b"payload"
    assert request.method == "PATCH"
    assert timeout == _TEST_TIMEOUT


def test_drive_storage_rejects_invalid_index_during_save_and_delete(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage rejects invalid index during save and delete."""
    storage = GoogleDriveStorage(cast(GoogleDriveClient, MemoryDrive()))
    monkeypatch.setattr(GoogleDriveStorage, "_ensure_folder", lambda _: "folder")
    monkeypatch.setattr(
        GoogleDriveStorage,
        "_get_index",
        lambda *_: {"schema_version": 1, "cycles": None},
    )
    with pytest.raises(DriveStorageError, match="invalid cycle data"):
        storage.save_cycle(Cycle("1", date(2026, 1, 1)))
    with pytest.raises(DriveStorageError, match="invalid cycle data"):
        storage.delete_cycle("1")


def test_drive_storage_rejects_invalid_cycle_file_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage rejects invalid cycle file ids."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    monkeypatch.setattr(GoogleDriveStorage, "_ensure_folder", lambda _: "folder")
    monkeypatch.setattr(
        GoogleDriveStorage,
        "_get_index",
        lambda *_: {"schema_version": 1, "cycles": [{"cycle_id": "1"}]},
    )
    with pytest.raises(DriveStorageError, match="invalid file ID"):
        storage.save_cycle(Cycle("1", date(2026, 1, 1)))
    with pytest.raises(DriveStorageError, match="invalid file ID"):
        storage.delete_cycle("1")


def test_drive_storage_requires_created_cycle_file_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage requires created cycle file id."""

    class NoIdDrive(MemoryDrive):
        """Provide the No Id Drive test fixture."""

        def create_file(self, *_: object, **__: object) -> dict[str, object]:
            """Perform the create file operation."""
            return {}

    storage = GoogleDriveStorage(cast(GoogleDriveClient, NoIdDrive()))
    monkeypatch.setattr(GoogleDriveStorage, "_ensure_folder", lambda _: "folder")
    monkeypatch.setattr(
        GoogleDriveStorage,
        "_get_index",
        lambda *_: {"schema_version": 1, "cycles": []},
    )
    monkeypatch.setattr(GoogleDriveStorage, "_save_index", lambda *_: None)

    with pytest.raises(DriveStorageError, match="cycle file ID"):
        storage.save_cycle(Cycle("1", date(2026, 1, 1)))


def test_drive_storage_reports_missing_and_invalid_delete_entries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage reports missing and invalid delete entries."""
    storage = GoogleDriveStorage(cast(GoogleDriveClient, MemoryDrive()))
    monkeypatch.setattr(GoogleDriveStorage, "_ensure_folder", lambda _: "folder")
    monkeypatch.setattr(
        GoogleDriveStorage,
        "_get_index",
        lambda *_: {"schema_version": 1, "cycles": []},
    )
    with pytest.raises(DriveStorageError, match="was not found"):
        storage.delete_cycle("missing")

    monkeypatch.setattr(
        GoogleDriveStorage,
        "_get_index",
        lambda *_: {
            "schema_version": 1,
            "cycles": [{"cycle_id": "1", "file_id": None}],
        },
    )
    with pytest.raises(DriveStorageError, match="invalid file ID"):
        storage.delete_cycle("1")


def test_drive_storage_reports_failure_to_restore_index_after_delete(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage reports failure to restore index after delete."""

    class FailingDeleteDrive(MemoryDrive):
        """Provide the Failing Delete Drive test fixture."""

        def delete_file(self, _: str) -> None:
            """Perform the delete file operation."""
            raise DriveStorageError("delete failed")

    storage = GoogleDriveStorage(cast(GoogleDriveClient, FailingDeleteDrive()))
    index = {"schema_version": 1, "cycles": [{"cycle_id": "1", "file_id": "file"}]}
    save_count = 0

    def fail_rollback(*_: object) -> None:
        """Perform the fail rollback operation."""
        nonlocal save_count
        save_count += 1
        if save_count == _ROLLBACK_ATTEMPTS:
            raise DriveStorageError("rollback failed")

    monkeypatch.setattr(GoogleDriveStorage, "_ensure_folder", lambda _: "folder")
    monkeypatch.setattr(GoogleDriveStorage, "_get_index", lambda *_: index)
    monkeypatch.setattr(GoogleDriveStorage, "_save_index", fail_rollback)

    with pytest.raises(DriveStorageError, match="restoring its Drive index"):
        storage.delete_cycle("1")

    assert storage._folder_id is None


def test_drive_storage_handles_missing_and_invalid_app_folder_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage handles missing and invalid app folder ids."""

    class ListingClient:
        """Provide the Listing Client test fixture."""

        def __init__(self, files: list[dict[str, object]]) -> None:
            """Initialize the instance."""
            self.files = files

        def list_files(self, *_: object) -> list[dict[str, object]]:
            """Perform the list files operation."""
            return self.files

    missing_folder = GoogleDriveStorage(
        cast(GoogleDriveClient, ListingClient([{"name": "folder"}]))
    )
    with pytest.raises(DriveStorageError, match="invalid folder ID"):
        missing_folder.delete_app_data()

    monkeypatch.setattr(
        GoogleDriveStorage, "_ensure_folder", lambda _: pytest.fail("unexpected")
    )
    listed = iter([[{"name": "Karta_Rotzera_NPR"}]])
    monkeypatch.setattr(
        ListingClient,
        "list_files",
        lambda self, *_: next(listed),
    )
    invalid_folder = GoogleDriveStorage(cast(GoogleDriveClient, ListingClient([])))
    with pytest.raises(DriveStorageError, match="invalid folder ID"):
        invalid_folder.delete_app_data()


def test_drive_storage_does_not_delete_files_without_valid_metadata() -> None:
    """Test drive storage does not delete files without valid metadata."""

    class ListingClient:
        """Provide the Listing Client test fixture."""

        def __init__(self) -> None:
            """Initialize the instance."""
            self.responses = iter(
                [
                    [{"id": "folder"}],
                    [{"name": "settings.json"}],
                    [{"id": "unmanaged", "name": "personal.txt"}],
                ]
            )

        def list_files(self, *_: object) -> list[dict[str, object]]:
            """Perform the list files operation."""
            return next(self.responses)

    storage = GoogleDriveStorage(cast(GoogleDriveClient, ListingClient()))
    assert storage.delete_app_data() == 0


def test_drive_storage_wraps_invalid_saved_preference_bytes() -> None:
    """Test drive storage wraps invalid saved preference bytes."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_preferences(UserPreferences())
    settings_id = next(
        file_id
        for file_id, item in drive.files.items()
        if item["name"] == "settings.json"
    )
    drive.contents[settings_id] = b"\xff"

    with pytest.raises(DriveStorageError, match="settings file is unreadable"):
        GoogleDriveStorage(cast(GoogleDriveClient, drive)).load_preferences()


def test_drive_storage_updates_cached_preferences_file() -> None:
    """Test drive storage updates cached preferences file."""
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    preferences = UserPreferences()
    storage.save_preferences(preferences)
    storage.save_preferences(preferences)
    assert storage.load_preferences() == preferences


def test_drive_storage_rejects_missing_created_preference_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage rejects missing created preference id."""

    class NoIdDrive(MemoryDrive):
        """Provide the No Id Drive test fixture."""

        def create_file(self, *_: object, **__: object) -> dict[str, object]:
            """Perform the create file operation."""
            return {}

    storage = GoogleDriveStorage(cast(GoogleDriveClient, NoIdDrive()))
    monkeypatch.setattr(GoogleDriveStorage, "_ensure_folder", lambda _: "folder")
    monkeypatch.setattr(GoogleDriveStorage, "_find_preferences_file", lambda *_: None)

    with pytest.raises(DriveStorageError, match="settings file ID"):
        storage.save_preferences(UserPreferences())


def test_drive_storage_rejects_missing_found_preference_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage rejects missing found preference id."""

    class ListingClient:
        """Provide the Listing Client test fixture."""

        def list_files(self, *_: object) -> list[dict[str, object]]:
            """Perform the list files operation."""
            return [{"name": "settings.json"}]

    storage = GoogleDriveStorage(cast(GoogleDriveClient, ListingClient()))
    with pytest.raises(DriveStorageError, match="invalid settings file ID"):
        storage._find_preferences_file("folder")


def test_drive_storage_rejects_invalid_cached_folder_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage rejects invalid cached folder ids."""

    class ListingClient:
        """Provide the Listing Client test fixture."""

        def __init__(self, files: list[dict[str, object]]) -> None:
            """Initialize the instance."""
            self.files = files

        def list_files(self, *_: object) -> list[dict[str, object]]:
            """Perform the list files operation."""
            return self.files

        def create_file(self, *_: object) -> dict[str, object]:
            """Perform the create file operation."""
            return {}

    existing = GoogleDriveStorage(
        cast(GoogleDriveClient, ListingClient([{"name": "folder"}]))
    )
    with pytest.raises(DriveStorageError, match="invalid folder ID"):
        existing._ensure_folder()

    created = GoogleDriveStorage(cast(GoogleDriveClient, ListingClient([])))
    with pytest.raises(DriveStorageError, match="app folder ID"):
        created._ensure_folder()


def test_drive_storage_rejects_missing_or_invalid_index_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage rejects missing or invalid index ids."""

    class IndexClient:
        """Provide the Index Client test fixture."""

        def __init__(self, files: list[dict[str, object]]) -> None:
            """Initialize the instance."""
            self.files = files

        def list_files(self, *_: object) -> list[dict[str, object]]:
            """Perform the list files operation."""
            return self.files

        def create_file(self, *_: object) -> dict[str, object]:
            """Perform the create file operation."""
            return {}

    missing = GoogleDriveStorage(cast(GoogleDriveClient, IndexClient([])))
    monkeypatch.setattr(GoogleDriveStorage, "_rebuild_index", lambda *_: {"cycles": []})
    with pytest.raises(DriveStorageError, match="index file ID"):
        missing._get_index("folder")

    existing = GoogleDriveStorage(
        cast(GoogleDriveClient, IndexClient([{"name": "index.json"}]))
    )
    with pytest.raises(DriveStorageError, match="invalid index file ID"):
        existing._get_index("folder")


def test_drive_storage_rebuild_skips_non_cycle_files_and_rejects_bad_cycle_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test rebuild filtering and malformed cycle metadata handling."""

    class RebuildClient:
        """Provide the Rebuild Client test fixture."""

        def __init__(self, files: list[dict[str, object]]) -> None:
            """Initialize the instance."""
            self.files = files

        def list_files(self, *_: object) -> list[dict[str, object]]:
            """Perform the list files operation."""
            return self.files

        def download(self, _: str) -> bytes:
            """Perform the download operation."""
            return Cycle("1", date(2026, 1, 1)).to_json().encode()

    skipped = GoogleDriveStorage(
        cast(
            GoogleDriveClient,
            RebuildClient([{"name": "cycle-old.txt"}, {"name": 1}]),
        )
    )
    assert skipped._rebuild_index("folder")["cycles"] == []

    missing_id = GoogleDriveStorage(
        cast(GoogleDriveClient, RebuildClient([{"name": "cycle_1.json"}]))
    )
    with pytest.raises(DriveStorageError, match="without a valid ID"):
        missing_id._rebuild_index("folder")

    monkeypatch.setattr(
        RebuildClient,
        "download",
        lambda *_: b"\xff",
    )
    unreadable = GoogleDriveStorage(
        cast(
            GoogleDriveClient,
            RebuildClient([{"id": "file", "name": "cycle_1.json"}]),
        )
    )
    with pytest.raises(DriveStorageError, match="unreadable"):
        unreadable._rebuild_index("folder")


def test_drive_storage_requires_initialized_index_for_saving(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive storage requires initialized index for saving."""
    storage = GoogleDriveStorage(cast(GoogleDriveClient, MemoryDrive()))
    monkeypatch.setattr(GoogleDriveStorage, "_get_index", lambda *_: {})

    with pytest.raises(DriveStorageError, match="could not be initialized"):
        storage._save_index("folder", {"schema_version": 1, "cycles": []})


def test_drive_index_rejects_invalid_utf8() -> None:
    """Test drive index rejects invalid utf8."""
    with pytest.raises(DriveStorageError, match="index is unreadable"):
        _parse_index(b"\xff")


def test_drive_client_sends_access_token_as_bearer_auth() -> None:
    """Test drive client sends access token as bearer auth."""
    headers_seen: list[dict[str, str]] = []

    def transport(
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
        timeout: float,
    ) -> bytes:
        """Perform the transport operation."""
        del method, url, body, timeout
        headers_seen.append(headers)
        return b'{"files":[]}'

    client = GoogleDriveClient("test-access-token", transport=transport)

    client.list_files("trashed = false", "id")

    assert headers_seen[0]["Authorization"] == "Bearer test-access-token"
