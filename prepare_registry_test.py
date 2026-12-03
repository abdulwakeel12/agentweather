"""Add an opt-in registry cloud test to the existing pipeline and workflow."""
from pathlib import Path
import shutil

ROOT = Path.cwd()
PIPELINE = ROOT / 'run_experimental_pipeline.py'
WORKFLOW = ROOT / '.github/workflows/test_experimental_forecast.yml'


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one matching block; no files changed: {old[:100]!r}')
    return text.replace(old, new, 1)


HELPER = '''def resolve_model_source():
    source = os.environ.get("AGENTWEATHER_MODEL_SOURCE", "local_files")
    if source in {"local_files", "github_release"}:
        return BASE_DIR, {"source": source}
    if source != "hopsworks_registry":
        raise ValueError(f"Unknown model source: {source}")
    bundle_id = "57cd718d97001c64ff796e051385176a771858302f0df24d1398df1659183aaf"
    root = DATA_DIR / "registry_cache" / "selected_bundle_v1_57cd718d97001c64"
    report = read_json(root / "registry_verification.json")
    expected = {
        "model_name": "agentweather_selected_forecast_bundle",
        "model_version": 1,
        "bundle_id": bundle_id,
        "files_verified": 14,
        "status": "files_verified_not_deployed",
    }
    if any(report.get(key) != value for key, value in expected.items()):
        raise ValueError("Registry verification report does not match pinned bundle.")
    if read_json(root / "evaluation_plan.json") != read_json(BASE_DIR / "evaluation_plan.json"):
        raise ValueError("Registry plan differs from repository plan.")
    return root, {"source": source, **expected}


'''

STEPS = '''      - name: Download and verify registry bundle for manual test
        if: inputs.model_source == 'hopsworks_registry'
        shell: bash
        env:
          HOPSWORKS_API_KEY: ${{ secrets.HOPSWORKS_API_KEY }}
          HOPSWORKS_HOST: eu-west.cloud.hopsworks.ai
          HOPSWORKS_PROJECT: agentweather_wakeel12
        run: |
          set -euo pipefail
          test -n "$HOPSWORKS_API_KEY"
          python -m venv "$RUNNER_TEMP/registry-venv"
          "$RUNNER_TEMP/registry-venv/bin/python" -m pip install \\
            "hopsworks==5.2.3" python-dotenv --timeout 300 --retries 5
          "$RUNNER_TEMP/registry-venv/bin/python" verify_forecast_bundle.py
          cp data/registry_cache/selected_bundle_v1_57cd718d97001c64/registry_verification.json \\
            cloud-test/registry_bundle_verification.json

'''


def main():
    original_pipeline = PIPELINE.read_text(encoding='utf-8-sig')
    original_workflow = WORKFLOW.read_text(encoding='utf-8-sig')
    if 'def resolve_model_source():' in original_pipeline or '      model_source:' in original_workflow:
        raise SystemExit('Registry changes already present. No files changed.')
    if not (ROOT / 'verify_forecast_bundle.py').is_file():
        raise FileNotFoundError('verify_forecast_bundle.py is required in the project root.')
    receipt = ROOT / 'data/hopsworks/forecast_bundle_57cd718d97001c64ff796e051385176a771858302f0df24d1398df1659183aaf.json'
    if not receipt.is_file():
        raise FileNotFoundError(f'Registry receipt is required: {receipt}')
    p = replace_once(original_pipeline, 'import json\n', 'import json\nimport os\n')
    p = replace_once(p, 'def run_pipeline():\n', HELPER + 'def run_pipeline():\n')
    p = replace_once(p, '        print("Run:", run_id)\n',
        '        print("Run:", run_id)\n'
        '        model_root, model_provenance = resolve_model_source()\n'
        '        log["model_provenance"] = model_provenance\n'
        '        print("Model source:", model_provenance["source"], flush=True)\n')
    p = replace_once(p, 'AgentWeatherForecaster(project_dir=BASE_DIR)',
        'AgentWeatherForecaster(project_dir=model_root)')
    p = replace_once(p, 'read_history(DATA_DIR / "splits/train.csv")',
        'read_history(forecaster.project_dir / "data/splits/train.csv")')
    p = replace_once(p, '                    BASE_DIR / "evaluation_plan.json"',
        '                    model_root / "evaluation_plan.json"')
    w = replace_once(original_workflow, '    inputs:\n', '''    inputs:
      model_source:
        description: "Model source (registry is a manual test)"
        required: true
        default: github_release
        type: choice
        options:
          - github_release
          - hopsworks_registry
''')
    w = replace_once(w, '      - name: Run experimental pipeline\n',
        STEPS + '      - name: Run experimental pipeline\n'
        '        env:\n'
        "          AGENTWEATHER_MODEL_SOURCE: ${{ inputs.model_source || 'github_release' }}\n")
    w = replace_once(w, '      - name: Publish verified results to dashboard\n',
        '      - name: Publish verified results to dashboard\n'
        "        if: inputs.model_source != 'hopsworks_registry'\n")
    compile(p, str(PIPELINE), 'exec')
    for path in (PIPELINE, WORKFLOW):
        backup = path.with_name(path.name + '.before-registry-test.bak')
        if backup.exists():
            raise FileExistsError(f'Backup already exists: {backup}')
    for path in (PIPELINE, WORKFLOW):
        shutil.copy2(path, path.with_name(path.name + '.before-registry-test.bak'))
    PIPELINE.write_text(p, encoding='utf-8')
    WORKFLOW.write_text(w, encoding='utf-8')
    print('Updated pipeline and workflow. Original files backed up beside them.')
    print('Default remains github_release. Registry test saves artifacts without publishing the dashboard.')


if __name__ == '__main__':
    main()
