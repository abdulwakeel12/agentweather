"""Verify the registered forecast bundle without deploying it."""

import hashlib
import json
import os
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

BASE = Path(__file__).resolve().parent

BUNDLE_ID = (
    "57cd718d97001c64ff796e051385176a771858302f0df24d1398df1659183aaf"
)
ARCHIVE_HASH = (
    "5d562f1b94356f834cb1c466a6c42fc4f10e692cf8f62280f527b9e90aeca39d"
)
MODEL_NAME = "agentweather_selected_forecast_bundle"
PROJECT = "agentweather_wakeel12"
VERSION = 1


def digest(path):
    checksum = hashlib.sha256()

    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(block)

    return checksum.hexdigest()


def safe_name(name):
    path = PurePosixPath(name)

    if (
        not name
        or path.is_absolute()
        or path.as_posix() != name
        or ".." in path.parts
        or "\\" in name
        or ":" in name
        or any(part.endswith((".", " ")) for part in path.parts)
    ):
        raise ValueError(f"Unsafe archive path: {name}")

    return path


def extract_verified(archive, manifest, destination):
    files = manifest["files"]

    if manifest["format_version"] != 1 or len(files) != 14:
        raise ValueError("Unexpected bundle format or file count.")

    with zipfile.ZipFile(archive) as zipped:
        entries = zipped.infolist()
        names = [entry.filename for entry in entries]

        if len(names) != len(set(names)) or set(names) != set(files):
            raise ValueError("Duplicate or unexpected archive members.")

        if len({name.casefold() for name in names}) != len(names):
            raise ValueError("Case-insensitive path collision.")

        for entry in entries:
            relative = safe_name(entry.filename)

            if entry.is_dir() or stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError("Unexpected directory or symbolic link.")

            expected = files[entry.filename]

            if entry.file_size != expected["bytes"]:
                raise ValueError(f"Size mismatch: {entry.filename}")

            target = destination.joinpath(*relative.parts)
            target.resolve().relative_to(destination.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)

            with zipped.open(entry) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)

            if digest(target) != expected["sha256"]:
                raise ValueError(f"Checksum mismatch: {entry.filename}")

            print(f"PASS: {entry.filename}")

    plan = json.loads(
        (destination / "evaluation_plan.json").read_text(
            encoding="utf-8"
        )
    )

    if plan["selected_models"] != manifest["selected_models"]:
        raise ValueError("Plan and manifest model selections differ.")

    if plan["forecast_horizons_hours"] != list(range(1, 25)):
        raise ValueError("Unexpected forecast horizons.")


def main():
    receipt_path = (
        BASE
        / "data"
        / "hopsworks"
        / f"forecast_bundle_{BUNDLE_ID}.json"
    )
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))

    expected = {
        "project": PROJECT,
        "model_name": MODEL_NAME,
        "model_version": VERSION,
        "bundle_id": BUNDLE_ID,
        "archive_sha256": ARCHIVE_HASH,
        "manifest_sha256": BUNDLE_ID,
        "deployed": False,
    }

    if receipt != expected:
        raise ValueError(
            "Receipt differs from the registered bundle details."
        )

    cache = BASE / "data" / "registry_cache"
    destination = (
        cache / f"selected_bundle_v{VERSION}_{BUNDLE_ID[:16]}"
    )

    if destination.exists():
        raise FileExistsError(
            "Destination already exists; it will not be overwritten: "
            f"{destination}"
        )

    import hopsworks
    from dotenv import load_dotenv

    load_dotenv(BASE / ".env")

    settings = {
        key: os.getenv(key, "").strip()
        for key in (
            "HOPSWORKS_HOST",
            "HOPSWORKS_PROJECT",
            "HOPSWORKS_API_KEY",
        )
    }

    if (
        not all(settings.values())
        or settings["HOPSWORKS_PROJECT"] != PROJECT
    ):
        raise ValueError(
            "Missing settings or incorrect Hopsworks project."
        )

    project = hopsworks.login(
        host=settings["HOPSWORKS_HOST"],
        port=443,
        project=PROJECT,
        api_key_value=settings["HOPSWORKS_API_KEY"],
        engine="python",
    )

    if project.name != PROJECT:
        raise ValueError("Connected to unexpected project.")

    registry = project.get_model_registry()
    model = registry.get_model(MODEL_NAME, version=VERSION)

    if model is None or int(model.version) != VERSION:
        raise ValueError("Requested registry version was not found.")

    print(
        "Downloading selected forecast bundle version 1...",
        flush=True,
    )
    downloaded = Path(model.download())

    archives = list(downloaded.rglob("forecast_bundle.zip"))

    if len(archives) != 1:
        raise ValueError("Expected exactly one forecast_bundle.zip.")

    archive = archives[0]
    manifest_path = archive.parent / "bundle_manifest.json"

    if digest(archive) != ARCHIVE_HASH:
        raise ValueError(
            "Downloaded archive checksum differs from receipt."
        )

    if digest(manifest_path) != BUNDLE_ID:
        raise ValueError(
            "Downloaded manifest checksum differs from receipt."
        )

    manifest = json.loads(
        manifest_path.read_text(encoding="utf-8")
    )

    print("PASS: archive and manifest match registration checksums.")

    cache.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix="verify_", dir=cache
    ) as tmp:
        staging = Path(tmp) / "bundle"
        staging.mkdir()

        extract_verified(archive, manifest, staging)

        report = {
            **expected,
            "status": "files_verified_not_deployed",
            "files_verified": 14,
            "prediction_equivalence_tested": False,
        }

        (staging / "registry_verification.json").write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8",
        )

        staging.rename(destination)

    print("SUCCESS: all 14 bundle files verified.")
    print(f"Verified bundle: {destination}")
    print(
        "No models executed or promoted. "
        "Hourly forecasting is unchanged."
    )


if __name__ == "__main__":
    main()