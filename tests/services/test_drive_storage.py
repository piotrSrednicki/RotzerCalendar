import json
from datetime import date
from typing import cast

import pytest

from rotzercalendar.models.cycle import Cycle
from rotzercalendar.models.preferences import UserPreferences
from rotzercalendar.services.drive_storage import (
    DriveStorageError,
    GoogleDriveClient,
    GoogleDriveStorage,
    _parse_index,
)

_APP_MANAGED_FILE_COUNT = 4
_CYCLE_STORAGE_FILE_COUNT = 2


class MemoryDrive:
    def __init__(self) -> None:
        self.files: dict[str, dict[str, object]] = {}
        self.contents: dict[str, bytes] = {}
        self._next_id = 1

    def list_files(self, query: str, fields: str) -> list[dict[str, object]]:
        del fields
        return [
            {"id": file_id, "name": item["name"]}
            for file_id, item in self.files.items()
            if not item.get("trashed", False) and _matches(item, query)
        ]

    def delete_file(self, file_id: str) -> None:
        self.files.pop(file_id)
        self.contents.pop(file_id, None)

    def create_file(
        self,
        name: str,
        mime_type: str,
        content: bytes | None = None,
        parent_id: str | None = None,
    ) -> dict[str, object]:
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
        return self.contents[file_id]

    def update_file(self, file_id: str, content: bytes) -> dict[str, object]:
        self.contents[file_id] = content
        return {"id": file_id}


def _matches(item: dict[str, object], query: str) -> bool:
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
    class FailingCycleDeleteDrive(MemoryDrive):
        def delete_file(self, file_id: str) -> None:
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


def test_drive_storage_refuses_to_replace_malformed_index() -> None:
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
    with pytest.raises(DriveStorageError, match="unsupported format"):
        _parse_index(b'{"schema_version":2,"cycles":[]}')


def test_drive_storage_loads_defaults_and_roundtrips_preferences() -> None:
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
    drive = MemoryDrive()
    storage = GoogleDriveStorage(cast(GoogleDriveClient, drive))
    storage.save_cycle(Cycle("1", date(2026, 1, 1)))

    assert storage.delete_app_data() == _CYCLE_STORAGE_FILE_COUNT
    assert not drive.files
    assert storage.delete_app_data() == 0
    assert not drive.files


def test_drive_storage_reports_partial_delete_failure() -> None:
    class FailingDeleteDrive(MemoryDrive):
        def delete_file(self, file_id: str) -> None:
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
    requests: list[tuple[str, str]] = []

    def transport(
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
        timeout: float,
    ) -> bytes:
        del headers, body, timeout
        requests.append((method, url))
        return b""

    client = GoogleDriveClient("test-access-token", transport=transport)

    client.delete_file("file/id")

    assert requests == [
        ("DELETE", "https://www.googleapis.com/drive/v3/files/file%2Fid")
    ]


def test_drive_client_sends_access_token_as_bearer_auth() -> None:
    headers_seen: list[dict[str, str]] = []

    def transport(
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
        timeout: float,
    ) -> bytes:
        del method, url, body, timeout
        headers_seen.append(headers)
        return b'{"files":[]}'

    client = GoogleDriveClient("test-access-token", transport=transport)

    client.list_files("trashed = false", "id")

    assert headers_seen[0]["Authorization"] == "Bearer test-access-token"
