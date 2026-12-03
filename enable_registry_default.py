import shutil
from pathlib import Path

path = Path(".github/workflows/test_experimental_forecast.yml")
original = path.read_text(encoding="utf-8-sig")

changes = [
    (
        'description: "Model source (registry is a manual test)"',
        'description: "Model source (verified registry is the default)"',
    ),
    ("default: github_release", "default: hopsworks_registry"),
    (
        "name: Download and verify registry bundle for manual test",
        "name: Download and verify registry bundle",
    ),
    (
        "if: inputs.model_source == 'hopsworks_registry'",
        "if: (inputs.model_source || 'hopsworks_registry') == 'hopsworks_registry'",
    ),
    (
        "AGENTWEATHER_MODEL_SOURCE: ${{ inputs.model_source || 'github_release' }}",
        "AGENTWEATHER_MODEL_SOURCE: ${{ inputs.model_source || 'hopsworks_registry' }}",
    ),
    (
        (
            "      - name: Publish verified results to dashboard\n"
            "        if: inputs.model_source != 'hopsworks_registry'\n"
        ),
        "      - name: Publish verified results to dashboard\n",
    ),
]

updated = original
for old, new in changes:
    if updated.count(old) != 1:
        raise SystemExit(
            f"Expected one matching block. No changes saved:\n{old}"
        )
    updated = updated.replace(old, new, 1)

backup = path.with_name(path.name + ".before-registry-default.bak")
if backup.exists():
    raise SystemExit(f"Backup already exists. No changes saved: {backup}")

shutil.copy2(path, backup)
path.write_text(updated, encoding="utf-8")

print("Registry is now the default.")
print("Successful runs can publish the dashboard.")