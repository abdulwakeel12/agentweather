# Contributing to AgentWeather

Use Python 3.11 and a topic branch. Follow the [dashboard setup](README.md#run-the-packaged-dashboard) for UI work. For pipeline changes use the [full environment instructions](README.md#full-local-pipeline). Copy missing settings from `.env.example` into a private local environment. Do not overwrite existing credentials.

## Local checks

From the repository root in the pipeline environment run

```powershell
python -m pip check
python -m unittest discover -s tests -t . -v
git diff --check
```

Review skipped tests separately. Offline tests cannot establish remote permissions. For UI changes launch `python -m streamlit run deployment/dashboard.py` and check both historical and experimental views.

Before moving a module, check [the inventory](docs/script_inventory.md), imports, subprocess commands, file-relative paths and workflow names. Preserve the hosted Streamlit entry point. Keep generated data, model bundles, credentials and temporary archives out of changes. Review staged files with `git diff --cached --stat`. Do not enable remote writes or training for a documentation check.
