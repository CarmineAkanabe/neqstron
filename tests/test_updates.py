import hashlib
import json

import pytest

from neqstron import updates
from neqstron.cli import main


class _Response:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None

    def read(self):
        return self.data


def _release(version, executable=None, checksum=None):
    assets = []
    for name, url in (
        (updates.EXECUTABLE_NAME, executable),
        (updates.CHECKSUM_NAME, checksum),
    ):
        if url:
            assets.append({"name": name, "browser_download_url": url})
    return {
        "tag_name": f"v{version}",
        "html_url": f"https://github.com/{updates.OWNER}/{updates.REPOSITORY}/releases/tag/v{version}",
        "assets": assets,
    }


def test_check_for_updates_reports_a_newer_release(monkeypatch):
    monkeypatch.setattr(updates, "current_version", lambda: "0.1.0")
    monkeypatch.setattr(
        updates.urllib.request,
        "urlopen",
        lambda request, timeout: _Response(json.dumps(_release("0.2.0")).encode()),
    )

    info = updates.check_for_updates()

    assert info.update_available
    assert info.latest_version == "0.2.0"
    assert info.release_url.endswith("/v0.2.0")


def test_check_for_updates_reports_current_release(monkeypatch):
    monkeypatch.setattr(updates, "current_version", lambda: "0.2.0")
    monkeypatch.setattr(
        updates.urllib.request,
        "urlopen",
        lambda request, timeout: _Response(json.dumps(_release("0.2.0")).encode()),
    )

    assert not updates.check_for_updates().update_available


def test_cli_check_updates_prints_release_status(monkeypatch, capsys):
    info = updates.UpdateInfo(
        current_version="0.1.0",
        latest_version="0.2.0",
        update_available=True,
        release_url="https://github.com/CarmineAkanabe/neqstron/releases/tag/v0.2.0",
        executable_url=None,
        checksum_url=None,
    )
    monkeypatch.setattr(updates, "check_for_updates", lambda: info)

    assert main(["--check-updates"]) == 0
    output = capsys.readouterr().out
    assert "Update available" in output
    assert "v0.2.0" in output


def test_cli_download_update_saves_to_requested_path(monkeypatch, tmp_path, capsys):
    info = updates.UpdateInfo(
        current_version="0.1.0",
        latest_version="0.2.0",
        update_available=True,
        release_url="https://github.com/CarmineAkanabe/neqstron/releases/tag/v0.2.0",
        executable_url=None,
        checksum_url=None,
    )
    destination = tmp_path / "neqstron.exe"
    monkeypatch.setattr(updates, "check_for_updates", lambda: info)
    monkeypatch.setattr(updates, "download_update", lambda received_info, path: destination)

    assert main(["--download-update", str(destination)]) == 0
    assert str(destination) in capsys.readouterr().out


def test_download_update_verifies_checksum_and_does_not_overwrite(monkeypatch, tmp_path):
    executable = b"test executable bytes"
    checksum = f"{hashlib.sha256(executable).hexdigest()}  neqstron.exe\n".encode()
    urls = {
        "https://github.com/CarmineAkanabe/neqstron/releases/download/v0.2.0/neqstron.exe": executable,
        "https://github.com/CarmineAkanabe/neqstron/releases/download/v0.2.0/neqstron.exe.sha256": checksum,
    }
    monkeypatch.setattr(updates, "_read_url", lambda url, timeout: urls[url])
    info = updates.UpdateInfo(
        current_version="0.1.0",
        latest_version="0.2.0",
        update_available=True,
        release_url="https://github.com/CarmineAkanabe/neqstron/releases/tag/v0.2.0",
        executable_url="https://github.com/CarmineAkanabe/neqstron/releases/download/v0.2.0/neqstron.exe",
        checksum_url="https://github.com/CarmineAkanabe/neqstron/releases/download/v0.2.0/neqstron.exe.sha256",
    )
    destination = tmp_path / "downloads" / "neqstron.exe"

    assert updates.download_update(info, destination) == destination
    assert destination.read_bytes() == executable
    with pytest.raises(updates.UpdateError, match="Could not save"):
        updates.download_update(info, destination)


def test_download_update_rejects_bad_checksum_without_writing(monkeypatch, tmp_path):
    executable = b"test executable bytes"
    urls = {
        "https://github.com/CarmineAkanabe/neqstron/releases/download/v0.2.0/neqstron.exe": executable,
        "https://github.com/CarmineAkanabe/neqstron/releases/download/v0.2.0/neqstron.exe.sha256": (
            f"{'0' * 64}  neqstron.exe\n".encode()
        ),
    }
    monkeypatch.setattr(updates, "_read_url", lambda url, timeout: urls[url])
    info = updates.UpdateInfo(
        current_version="0.1.0",
        latest_version="0.2.0",
        update_available=True,
        release_url="https://github.com/CarmineAkanabe/neqstron/releases/tag/v0.2.0",
        executable_url="https://github.com/CarmineAkanabe/neqstron/releases/download/v0.2.0/neqstron.exe",
        checksum_url="https://github.com/CarmineAkanabe/neqstron/releases/download/v0.2.0/neqstron.exe.sha256",
    )
    destination = tmp_path / "neqstron.exe"

    with pytest.raises(updates.UpdateError, match="does not match"):
        updates.download_update(info, destination)
    assert not destination.exists()
