from __future__ import annotations

import hashlib
import importlib.metadata
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

OWNER = "CarmineAkanabe"
REPOSITORY = "neqstron"
API_URL = f"https://api.github.com/repos/{OWNER}/{REPOSITORY}/releases/latest"
EXECUTABLE_NAME = "neqstron.exe"
CHECKSUM_NAME = f"{EXECUTABLE_NAME}.sha256"
DEFAULT_TIMEOUT = 3
DOWNLOAD_TIMEOUT = 30

_VERSION_PATTERN = re.compile(r"v?(\d+)\.(\d+)\.(\d+)\Z")
_CHECKSUM_PATTERN = re.compile(r"([0-9a-fA-F]{64})\s+\*?neqstron\.exe\s*\Z")


class UpdateError(Exception):
    pass


@dataclass(frozen=True)
class UpdateInfo:
    current_version: str
    latest_version: str
    update_available: bool
    release_url: str
    executable_url: str | None
    checksum_url: str | None


def current_version() -> str:
    try:
        return importlib.metadata.version(REPOSITORY)
    except importlib.metadata.PackageNotFoundError as exc:
        raise UpdateError(
            "Could not determine the installed Neqstron version. "
            "Reinstall the package or executable and try again."
        ) from exc


def _version_key(version: str) -> tuple[int, int, int]:
    match = _VERSION_PATTERN.fullmatch(version)
    if match is None:
        raise UpdateError(f"Unsupported release version '{version}'; expected X.Y.Z.")
    return tuple(int(part) for part in match.groups())


def _read_url(url: str, timeout: int) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Neqstron",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpdateError(f"Could not reach GitHub ({exc}). Check your connection and try again.") from exc


def _release_url(value: object) -> str:
    if not isinstance(value, str):
        raise UpdateError("GitHub returned a release without a valid release-page URL.")
    parsed = urllib.parse.urlparse(value)
    expected_path = f"/{OWNER}/{REPOSITORY}/releases/tag/"
    if parsed.scheme != "https" or parsed.hostname != "github.com" or not parsed.path.startswith(expected_path):
        raise UpdateError("GitHub returned an unexpected release-page URL.")
    return value


def _asset_url(assets: object, asset_name: str) -> str | None:
    if not isinstance(assets, list):
        return None
    for asset in assets:
        if isinstance(asset, dict) and asset.get("name") == asset_name:
            value = asset.get("browser_download_url")
            if not isinstance(value, str):
                return None
            parsed = urllib.parse.urlparse(value)
            expected_path = f"/{OWNER}/{REPOSITORY}/releases/download/"
            if parsed.scheme != "https" or parsed.hostname != "github.com" or not parsed.path.startswith(expected_path):
                raise UpdateError(f"GitHub returned an unexpected download URL for {asset_name}.")
            return value
    return None


def check_for_updates(timeout: int = DEFAULT_TIMEOUT) -> UpdateInfo:
    installed = current_version()
    try:
        release = json.loads(_read_url(API_URL, timeout))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise UpdateError("GitHub returned invalid release information.") from exc
    if not isinstance(release, dict):
        raise UpdateError("GitHub returned invalid release information.")

    tag = release.get("tag_name")
    if not isinstance(tag, str):
        raise UpdateError("GitHub returned a release without a version tag.")
    latest = tag[1:] if tag.startswith("v") else tag
    update_available = _version_key(latest) > _version_key(installed)
    return UpdateInfo(
        current_version=installed,
        latest_version=latest,
        update_available=update_available,
        release_url=_release_url(release.get("html_url")),
        executable_url=_asset_url(release.get("assets"), EXECUTABLE_NAME),
        checksum_url=_asset_url(release.get("assets"), CHECKSUM_NAME),
    )


def download_update(info: UpdateInfo, destination: Path | str, timeout: int = DOWNLOAD_TIMEOUT) -> Path:
    if not info.update_available:
        raise UpdateError(f"Neqstron {info.current_version} is already up to date.")
    if not info.executable_url or not info.checksum_url:
        raise UpdateError("The latest release is missing the executable or its SHA-256 checksum.")

    checksum_text = _read_url(info.checksum_url, timeout).decode("ascii", errors="replace").strip()
    checksum_match = _CHECKSUM_PATTERN.fullmatch(checksum_text)
    if checksum_match is None:
        raise UpdateError("The release checksum file has an invalid format.")

    executable = _read_url(info.executable_url, timeout)
    actual_hash = hashlib.sha256(executable).hexdigest()
    expected_hash = checksum_match.group(1).lower()
    if actual_hash != expected_hash:
        raise UpdateError("The downloaded executable does not match the published SHA-256 checksum.")

    output = Path(destination).expanduser()
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        created = False
        try:
            with output.open("xb") as stream:
                created = True
                stream.write(executable)
        except OSError as exc:
            if created:
                try:
                    output.unlink()
                except FileNotFoundError:
                    pass
                except OSError as cleanup_error:
                    raise UpdateError(
                        f"Could not save the verified download to {output}: {exc}. "
                        f"A partial file remains and could not be removed: {cleanup_error}"
                    ) from exc
            raise UpdateError(f"Could not save the verified download to {output}: {exc}") from exc
    except OSError as exc:
        raise UpdateError(f"Could not prepare the download location {output}: {exc}") from exc
    return output
