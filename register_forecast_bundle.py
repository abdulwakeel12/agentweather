"""Package existing selected models; optionally register without deploying."""

import argparse
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

BASE = Path(__file__).resolve().parent
NAME = "agentweather_selected_forecast_bundle"

EXPECTED = {
    "us_aqi",
    "temperature_c",
    "precipitation_mm",
    "humidity_pct",
    "uv_index",
    "wind_speed_ms",
    "rain_probability",
    "wind_direction_deg",
}


def digest(path):
    result = hashlib.sha256()

    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)

    return result.hexdigest()


def source(relative):
    item = PurePosixPath(relative)

    if (
        item.is_absolute()
        or ".." in item.parts
        or "\\" in relative
        or ":" in relative
    ):
        raise ValueError(f"Unsafe bundle path: {relative}")

    path = (BASE / relative).resolve()
    path.relative_to(BASE.resolve())

    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing or empty file: {relative}")

    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upload", action="store_true")
    args = parser.parse_args()

    plan_path = source("evaluation_plan.json")
    plan_hash = digest(plan_path)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    if set(plan["selected_models"]) != EXPECTED:
        raise ValueError("Expected all eight forecast outputs in the plan.")

    if plan["forecast_horizons_hours"] != list(range(1, 25)):
        raise ValueError("Expected horizons 1 through 24.")

    paths = {
        "evaluation_plan.json",
        "data/splits/train.csv",
    }

    for metric, choice in plan["selected_models"].items():
        folder = choice["directory"]

        if not folder.startswith("data/models/"):
            raise ValueError("Model directory must be under data/models.")

        family = choice["model"]

        if family == "lstm":
            names = ["candidate.keras", "metadata.json"]

        elif family == "sarimax":
            names = ["model_specification.json"]

        elif family in {"ridge", "random_forest"}:
            names = ["candidate.joblib"]

            if metric in {"rain_probability", "wind_direction_deg"}:
                names.append("metadata.json")

        else:
            raise ValueError(f"Unsupported model family: {family}")

        paths.update(f"{folder}/{name}" for name in names)

    files = {}

    for name in sorted(paths):
        path = source(name)
        files[name] = {
            "sha256": digest(path),
            "bytes": path.stat().st_size,
        }

    if files["evaluation_plan.json"]["sha256"] != plan_hash:
        raise ValueError("Plan changed during preparation.")

    manifest = {
        "format_version": 1,
        "status": "migration_bundle_not_deployed",
        "training_origin": (
            "existing_historical_models_not_retrained_from_hopsworks"
        ),
        "selected_models": plan["selected_models"],
        "files": files,
        "notes": [
            "No model promotion or retraining performed.",
            (
                "Runtime history and compatible inference dependencies "
                "are supplied separately."
            ),
            (
                "File checks establish packaging integrity, "
                "not forecast accuracy."
            ),
        ],
    }

    manifest_bytes = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()

    bundle_id = hashlib.sha256(manifest_bytes).hexdigest()
    total = sum(item["bytes"] for item in files.values())

    print(
        f"Validated {len(files)} files; "
        f"{total / 1024**2:.2f} MiB before compression."
    )
    print(f"Bundle ID: {bundle_id}")

    if not args.upload:
        print("CHECK PASSED. No connection or upload performed.")
        return

    receipt_path = (
        BASE
        / "data"
        / "hopsworks"
        / f"forecast_bundle_{bundle_id}.json"
    )

    if receipt_path.exists():
        raise FileExistsError(
            f"Registration receipt already exists: {receipt_path}"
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

    if not all(settings.values()):
        raise ValueError("Missing Hopsworks settings.")

    with tempfile.TemporaryDirectory(
        prefix="agentweather_bundle_"
    ) as tmp:
        package = Path(tmp)
        archive = package / "forecast_bundle.zip"

        with zipfile.ZipFile(
            archive, "w", zipfile.ZIP_DEFLATED
        ) as zipped:
            for name in files:
                zipped.write(source(name), arcname=name)

        # Verify the exact bytes inside the archive before uploading.
        with zipfile.ZipFile(archive) as zipped:
            if set(zipped.namelist()) != set(files):
                raise ValueError("Archive member mismatch.")

            for name, expected in files.items():
                checksum = hashlib.sha256()

                with zipped.open(name) as handle:
                    for block in iter(
                        lambda: handle.read(1024 * 1024), b""
                    ):
                        checksum.update(block)

                if checksum.hexdigest() != expected["sha256"]:
                    raise ValueError(
                        f"File changed while packaging: {name}"
                    )

        (package / "bundle_manifest.json").write_bytes(
            manifest_bytes
        )
        archive_hash = digest(archive)

        project = hopsworks.login(
            host=settings["HOPSWORKS_HOST"],
            port=443,
            project=settings["HOPSWORKS_PROJECT"],
            api_key_value=settings["HOPSWORKS_API_KEY"],
            engine="python",
        )

        if project.name != settings["HOPSWORKS_PROJECT"]:
            raise ValueError("Connected to unexpected project.")

        registry = project.get_model_registry()

        model = registry.python.create_model(
            name=NAME,
            description=(
                "Existing selected forecast models and history; "
                "migration bundle, not deployed. "
                "See bundle_manifest.json."
            ),
        )

        print("Uploading selected forecast bundle...", flush=True)
        model.save(str(package))

        receipt = {
            "project": project.name,
            "model_name": NAME,
            "model_version": int(model.version),
            "bundle_id": bundle_id,
            "archive_sha256": archive_hash,
            "manifest_sha256": bundle_id,
            "deployed": False,
        }

        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(
            json.dumps(receipt, indent=2) + "\n",
            encoding="utf-8",
        )

        print(f"SUCCESS: {NAME}, version {model.version}")
        print(f"Receipt: {receipt_path}")
        print("Hourly forecasting and original models are unchanged.")


if __name__ == "__main__":
    main()