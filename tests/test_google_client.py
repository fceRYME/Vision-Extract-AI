import google_client
from google_client import (
    DriveItem,
    extract_drive_file_id,
    is_text_design_file,
    list_drive_items,
)


class FakeRequest:
    def __init__(self, response):
        self._response = response

    def execute(self):
        return self._response


class FakeFilesResource:
    def __init__(self, pages):
        self._pages = pages
        self.calls = []

    def list(self, **kwargs):
        self.calls.append(kwargs)
        page_token = kwargs.get("pageToken")
        return FakeRequest(self._pages[page_token])


class FakeDriveService:
    def __init__(self, pages):
        self.files_resource = FakeFilesResource(pages)

    def files(self):
        return self.files_resource


def test_list_drive_items_uses_pagination_and_keeps_duplicate_names():
    drive = FakeDriveService(
        {
            None: {
                "files": [{"id": "1", "name": "Same", "mimeType": "text/plain"}],
                "nextPageToken": "page-2",
            },
            "page-2": {
                "files": [{"id": "2", "name": "Same", "mimeType": "text/plain"}],
            },
        }
    )

    items = list_drive_items(
        drive,
        query="trashed=false",
        fields="nextPageToken, files(id, name, mimeType)",
    )

    assert items == [
        DriveItem(id="1", name="Same", mime_type="text/plain"),
        DriveItem(id="2", name="Same", mime_type="text/plain"),
    ]
    assert [call["pageToken"] for call in drive.files_resource.calls] == [None, "page-2"]


def test_is_text_design_file_accepts_text_mime_or_txt_extension():
    assert is_text_design_file(DriveItem("1", "design.txt", "application/octet-stream"))
    assert is_text_design_file(DriveItem("2", "design", "text/plain"))
    assert not is_text_design_file(DriveItem("3", "design.pdf", "application/pdf"))


def test_extract_drive_file_id_supports_common_links():
    assert (
        extract_drive_file_id("https://drive.google.com/file/d/file-123_A/view?usp=sharing")
        == "file-123_A"
    )
    assert extract_drive_file_id("https://drive.google.com/open?id=file-456") == "file-456"
    assert extract_drive_file_id("https://example.com/image.png") is None


def test_bundle_dir_uses_pyinstaller_meipass(monkeypatch, tmp_path):
    monkeypatch.setattr(google_client.sys, "frozen", True, raising=False)
    monkeypatch.setattr(google_client.sys, "_MEIPASS", str(tmp_path), raising=False)

    assert google_client._bundle_dir() == tmp_path


def test_user_data_dir_uses_appdata_on_windows(monkeypatch, tmp_path):
    monkeypatch.setattr(google_client.os, "name", "nt")
    monkeypatch.setenv("APPDATA", str(tmp_path))

    data_dir = google_client._user_data_dir()

    assert data_dir == tmp_path / "DesignProcessor"
    assert data_dir.exists()


def test_revoke_credentials_removes_saved_tokens(monkeypatch, tmp_path):
    token_path = tmp_path / "token.json"
    legacy_token_path = tmp_path / "token.pickle"
    token_path.write_text("token", encoding="utf-8")
    legacy_token_path.write_text("legacy", encoding="utf-8")
    monkeypatch.setattr(google_client, "TOKEN_PATH", token_path)
    monkeypatch.setattr(google_client, "LEGACY_TOKEN_PATH", legacy_token_path)

    google_client.revoke_credentials()

    assert not token_path.exists()
    assert not legacy_token_path.exists()
