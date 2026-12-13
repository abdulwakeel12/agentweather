"""Export exact interventional SHAP values for historical linear Ridge outputs."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
METRICS = ("temperature_c", "us_aqi", "humidity_pct", "wind_speed_ms",
           "precipitation_mm", "uv_index")


def read_table(path):
    frame = pd.read_csv(path, index_col="hour_utc")
    frame.index = pd.to_datetime(frame.index, utc=True, errors="raise")
    if not frame.index.is_unique or not np.isfinite(frame.to_numpy(float)).all():
        raise ValueError(f"Duplicate hours or invalid values in {path.name}")
    return frame.sort_index()


def explain(folder, features):
    model = joblib.load(folder / "candidate.joblib")
    saved = read_table(folder / "selected_ridge_validation_predictions.csv")
    expected = pd.date_range(model["validation_start"], model["validation_end"], freq="h", tz="UTC")
    if not saved.index.equals(expected) or not features.index.equals(expected):
        raise ValueError("Validation timestamps differ")
    names = list(model["feature_columns"])
    if list(features.columns) != names:
        raise ValueError("Validation feature names or order differ")
    targets = list(model["target_columns"])
    if len(set(targets)) != len(targets):
        raise ValueError("Duplicate model outputs")
    output = {}
    for metric in METRICS:
        alpha = model["selected_alpha_by_metric"][metric]
        pipe = model["pipelines_by_alpha"][alpha]
        scaler, ridge = [step for _, step in pipe.steps]
        if not (isinstance(scaler, StandardScaler) and scaler.with_mean and isinstance(ridge, Ridge)):
            raise ValueError("Expected a centered StandardScaler followed by Ridge")
        columns = [f"{metric}_t_plus_{h}h" for h in range(1, 25)]
        indices = [targets.index(column) for column in columns]
        raw = pipe.predict(features)[:, indices]
        low, high = model["bounds"][metric]
        bounded = np.clip(raw, -np.inf if low is None else low, np.inf if high is None else high)
        if not np.allclose(bounded, saved[columns].to_numpy(), atol=1e-6, rtol=1e-7):
            raise ValueError(f"Saved predictions differ for {metric}")
        # The scaler stores the training means. In centered coordinates E[Z] = 0.
        # Each feature's marginal contribution is beta_j * Z_j for every coalition.
        z = scaler.transform(features)
        horizons = []
        for offset, index in enumerate(indices):
            base = float(ridge.intercept_[index])
            phi = z * ridge.coef_[index]
            if not np.allclose(base + phi.sum(axis=1), raw[:, offset], atol=1e-7, rtol=1e-8):
                raise ValueError(f"Additivity failed for {columns[offset]}")
            horizons.append(dict(base=base, importance=np.abs(phi).mean(axis=0).tolist(),
                                 contributions=phi[-1].tolist(), raw=float(raw[-1, offset]),
                                 bounded=float(bounded[-1, offset])))
        output[metric] = horizons
    return dict(run=folder.name, features=names, count=len(features),
                origin=features.index[-1].isoformat(), start=features.index[0].isoformat(),
                metrics=output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--features", type=Path, default=ROOT / "data/supervised/validation_X.csv")
    args = parser.parse_args()
    if not args.features.is_file():
        raise SystemExit(f"Missing validation features: {args.features}")
    features = read_table(args.features)
    folders = [args.model_dir] if args.model_dir else sorted(
        (ROOT / "data/models").glob("ridge_tuned_*"), reverse=True)
    for folder in folders:
        try:
            report = explain(folder, features)
        except (FileNotFoundError, KeyError, ValueError) as error:
            print(f"Skipped {folder.name}: {error}")
            continue
        path = ROOT / "deployment/ridge_shap.json"
        temp = path.with_suffix(".json.tmp")
        temp.write_text(json.dumps(report, allow_nan=False, separators=(",", ":")), encoding="utf-8")
        temp.replace(path)
        print(f"PASS: {folder.name}, {len(features)} validation hours, 144 outputs verified")
        print(path)
        return
    raise SystemExit("No matching Ridge candidate found. Check the messages above.")


if __name__ == "__main__":
    main()
