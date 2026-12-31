"""Historical RF/GB protocol with explicit provenance and isolated outputs."""
from __future__ import annotations

import argparse
import json
import math
import platform
import shutil
import tempfile
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
from rasterio.mask import mask as clip_mask
import geopandas as gpd
import sklearn
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.outliers_influence import variance_inflation_factor

from .prepare import BASINS, sha256

SEED = 123
# The historical operations are intentionally unchanged: selection uses all
# covariate rows before the random holdout and scaler fitting precedes inner CV.
PROFILES = {"full": {}, "smoke": {"rf": {"n_estimators": [20], "min_samples_split": [2], "min_samples_leaf": [1], "cv": 2}, "gb": {"n_estimators": [10], "learning_rate": [0.1], "max_depth": [3], "min_samples_split": [2], "min_samples_leaf": [1], "cv": 2}}}


def json_default(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def metrics(actual, predicted) -> dict:
    actual, predicted = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    return {"n": len(actual), "RMSE": float(np.sqrt(mean_squared_error(actual, predicted))), "MAE": float(mean_absolute_error(actual, predicted)), "R2": float(r2_score(actual, predicted))}


def select_historical(X: pd.DataFrame, threshold_corr=0.9, threshold_vif=10.0):
    """Preserve the original order-dependent selection, recording every decision."""
    original = list(X.columns)
    corr = X.corr().abs()
    upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
    dropped_corr = [column for column in upper.columns if any(upper[column] > threshold_corr)]
    remaining = X.drop(columns=dropped_corr)
    features = list(remaining.columns)
    dropped_vif = []
    while features:
        matrix = remaining[features].to_numpy(dtype=float)
        values = [float(variance_inflation_factor(matrix, index)) for index in range(len(features))]
        largest = max(values)
        if largest < threshold_vif:
            break
        name = features.pop(int(np.argmax(values)))
        dropped_vif.append({"variable": name, "VIF": largest})
    detail = {"protocol": "historical_pre_split", "source_order": original, "correlation_threshold": threshold_corr, "vif_threshold": threshold_vif, "dropped_correlation": dropped_corr, "dropped_vif": dropped_vif, "selected": features, "final_vif": [{"variable": name, "VIF": float(variance_inflation_factor(remaining[features].to_numpy(dtype=float), i))} for i, name in enumerate(features)]}
    return remaining[features], detail


def parameter_grid(model: str, p: int, profile: str) -> dict:
    if model == "rf":
        if profile == "smoke":
            return {"n_estimators": [20], "max_features": [1], "min_samples_split": [2], "min_samples_leaf": [1]}
        return {"n_estimators": [500], "max_features": np.arange(int(np.sqrt(p)), p + 1, 2), "min_samples_split": [2, 5, 10], "min_samples_leaf": [1, 2, 4]}
    if model == "gb":
        if profile == "smoke":
            return {"n_estimators": [10], "learning_rate": [0.1], "max_depth": [3], "min_samples_split": [2], "min_samples_leaf": [1]}
        return {"n_estimators": [100, 200, 500], "learning_rate": [0.01, 0.1, 0.2], "max_depth": [3, 4, 5], "min_samples_split": [2, 5, 10], "min_samples_leaf": [1, 2, 4]}
    raise ValueError(f"Unknown model: {model}")


def read_contract(input_root: Path, basin: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    directory = input_root.resolve() / basin
    meta = json.loads((directory / "metadata.json").read_text())
    if meta.get("schema_version") != 1 or meta.get("basin") != basin or meta.get("target") != "SOCS_Mg_ha":
        raise ValueError(f"Incompatible contract for {basin}")
    sites, covariates = pd.read_csv(directory / "sites.csv"), pd.read_csv(directory / "covariates.csv")
    rasters = pd.read_csv(directory / "rasters.csv")
    if sites.sample_id.duplicated().any() or covariates.sample_id.duplicated().any():
        raise ValueError("Duplicated sample identifiers")
    required = {"sample_id", "x", "y", "SOC_pct", "BD_g_cm3", "SOCS_Mg_ha"}
    if not required.issubset(sites.columns):
        raise ValueError("Missing required site fields")
    if not np.isfinite(sites[["x", "y", "SOC_pct", "BD_g_cm3", "SOCS_Mg_ha"]].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite soil or coordinate data")
    if not np.allclose(sites.SOCS_Mg_ha, sites.SOC_pct * sites.BD_g_cm3 * 30, atol=0.0051 if basin == "torobamba" else 1e-10):
        raise ValueError("Stock inconsistent with measurements and 30 cm depth")
    merged = sites[["sample_id", "SOCS_Mg_ha"]].merge(covariates, on="sample_id", how="inner", validate="one_to_one")
    if len(merged) != len(sites) or not np.isfinite(merged.drop(columns="sample_id").to_numpy(dtype=float)).all():
        raise ValueError("Covariate join or finite-value validation failed")
    if set(meta["predictors"]) != set(covariates.columns) - {"sample_id"}:
        raise ValueError("Covariate names do not match metadata")
    return merged.sort_values("sample_id").reset_index(drop=True), rasters, sites.sort_values("sample_id").reset_index(drop=True), meta


def raster_prediction(model, scaler, features: list[str], rasters: pd.DataFrame, meta: dict, output: Path, block_rows=256):
    paths = {row.variable: Path(row.path) for row in rasters.itertuples()}
    missing = [name for name in features if name not in paths]
    if missing:
        raise ValueError(f"Missing prediction rasters: {missing}")
    if not paths[features[0]].is_file():
        raise FileNotFoundError(paths[features[0]])
    with rasterio.open(paths[features[0]]) as first:
        profile = first.profile.copy()
        shape = (first.height, first.width)
        transform, crs = first.transform, first.crs
        if crs.to_epsg() != meta["epsg"]:
            raise ValueError("Prediction raster CRS mismatch")
    with rasterio.open(output, "w", driver="GTiff", height=shape[0], width=shape[1], count=1, dtype="float32", crs=crs, transform=transform, nodata=np.nan, compress="deflate") as dest:
        for row in range(0, shape[0], block_rows):
            window = Window(0, row, shape[1], min(block_rows, shape[0] - row))
            columns = []
            for feature in features:
                with rasterio.open(paths[feature]) as src:
                    if src.crs.to_epsg() != meta["epsg"] or src.width != shape[1] or src.height != shape[0] or src.transform != transform:
                        raise ValueError(f"Raster alignment mismatch: {feature}")
                    values = src.read(1, window=window).astype("float64")
                    valid = (src.read_masks(1, window=window) > 0) & np.isfinite(values)
                    if src.nodata is not None and np.isfinite(src.nodata):
                        valid &= values != src.nodata
                    values[~valid] = np.nan
                    columns.append(values)
            stacked = np.stack(columns, axis=-1)
            valid = np.isfinite(stacked).all(axis=2)
            predictions = np.full(window.height * window.width, np.nan, dtype="float32")
            if valid.any():
                predictions[valid.ravel()] = model.predict(scaler.transform(stacked[valid]))
            dest.write(predictions.reshape(window.height, window.width), 1, window=window)


def run_model(input_root: Path, output_root: Path, basin: str, model: str, profile: str, jobs: int) -> Path:
    if model not in {"rf", "gb"} or profile not in PROFILES:
        raise ValueError("Unsupported model or profile")
    output = output_root.resolve() / profile / basin / model
    if output.exists():
        raise FileExistsError(output)
    merged, rasters, sites, meta = read_contract(input_root, basin)
    X = merged.drop(columns=["sample_id", "SOCS_Mg_ha"])
    y = merged["SOCS_Mg_ha"]
    selected, selection = select_historical(X)
    if not selected.columns.tolist():
        raise ValueError("No predictors survived historical selection")
    train_idx, test_idx = train_test_split(np.arange(len(merged)), test_size=0.2, random_state=SEED)
    X_train, X_test = selected.iloc[train_idx], selected.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    scaler = StandardScaler().fit(X_train)
    scaled_train, scaled_test = scaler.transform(X_train), scaler.transform(X_test)
    estimator = RandomForestRegressor(random_state=SEED) if model == "rf" else GradientBoostingRegressor(random_state=SEED)
    grid = parameter_grid(model, selected.shape[1], profile)
    search = GridSearchCV(estimator, grid, cv=PROFILES[profile].get("cv", 5), scoring="neg_mean_squared_error", n_jobs=jobs, return_train_score=False)
    search.fit(scaled_train, y_train)
    fitted, train_pred, test_pred = search.best_estimator_, search.predict(scaled_train), search.predict(scaled_test)
    predictions = pd.DataFrame({"sample_id": merged.sample_id, "observed": y, "predicted": np.nan, "split": "train"})
    predictions.loc[train_idx, "predicted"] = train_pred
    predictions.loc[test_idx, "split"] = "test"
    predictions.loc[test_idx, "predicted"] = test_pred
    predictions = predictions.sort_values("sample_id").reset_index(drop=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix=f".{model}-", dir=output.parent))
    try:
        prediction_path = scratch / "soc_prediction.tif"
        raster_prediction(fitted, scaler, selected.columns.tolist(), rasters, meta, prediction_path)
        boundary = gpd.read_file(meta["boundary_path"])
        if boundary.crs.to_epsg() != meta["epsg"]:
            raise ValueError("Boundary CRS mismatch")
        with rasterio.open(prediction_path) as src:
            clipped, clipped_transform = clip_mask(src, boundary.geometry, crop=True, nodata=np.nan)
            clipped_meta = src.meta.copy()
            clipped_meta.update(height=clipped.shape[1], width=clipped.shape[2], transform=clipped_transform)
        with rasterio.open(scratch / "soc_prediction_masked.tif", "w", **clipped_meta) as dst:
            dst.write(clipped)
        grid_table = pd.DataFrame([{**params, "mean_test_neg_mse": score, "rank": rank} for params, score, rank in zip(search.cv_results_["params"], search.cv_results_["mean_test_score"], search.cv_results_["rank_test_score"])])
        grid_table.to_csv(scratch / "cv_results.csv", index=False)
        predictions.to_csv(scratch / "predictions.csv", index=False)
        joblib.dump(fitted, scratch / "model.joblib")
        joblib.dump(scaler, scratch / "scaler.joblib")
        result = {"profile": profile, "basin": basin, "model": model, "split_seed": SEED, "estimator_seed": SEED, "cv": PROFILES[profile].get("cv", 5), "evaluation": "holdout_20_percent_train_test_split", "test_ids": [int(merged.sample_id.iloc[i]) for i in sorted(test_idx)], "train_ids": [int(merged.sample_id.iloc[i]) for i in sorted(train_idx)], "best_parameters": search.best_params_, "train_metrics": metrics(y_train, train_pred), "test_metrics": metrics(y_test, test_pred), "n_candidates": len(search.cv_results_["params"]), "selection": selection, "method_note": "Historical preprocessing and historical grids; scaler fit on training before inner CV. Not an external validation of historical spatial evaluation."}
        (scratch / "metrics.json").write_text(json.dumps(result, indent=2, sort_keys=True, default=json_default) + "\n")
        manifest = {"contract": meta, "feature_order": selected.columns.tolist(), "input_sites_sha256": sha256(input_root.resolve() / basin / "sites.csv"), "input_covariates_sha256": sha256(input_root.resolve() / basin / "covariates.csv"), "python": platform.python_version(), "platform": platform.platform(), "packages": {"numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__, **{name: __import__(name).__version__ for name in ["rasterio", "geopandas", "statsmodels", "joblib"]}}, "outputs": ["metrics.json", "cv_results.csv", "predictions.csv", "model.joblib", "scaler.joblib", "soc_prediction.tif", "soc_prediction_masked.tif"]}
        (scratch / "run_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True, default=json_default) + "\n")
        # Importance diagnostic only; cartographic outputs can be authored separately.
        if hasattr(fitted, "feature_importances_"):
            order = np.argsort(fitted.feature_importances_)
            fig, ax = plt.subplots(figsize=(7, 4.5))
            ax.barh(np.array(selected.columns)[order], fitted.feature_importances_[order])
            ax.set_xlabel("Feature importance"); fig.tight_layout()
            fig.savefig(scratch / "variable_importance.png", dpi=180); plt.close(fig)
        scratch.rename(output)
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise
    return output


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, required=True, help="Derived contract root (contains basin directories)")
    parser.add_argument("--output-root", type=Path, required=True, help="Fresh run root; profile and basin subdirectories are created")
    parser.add_argument("--basin", choices=["all", *BASINS], default="all")
    parser.add_argument("--model", choices=["all", "rf", "gb"], default="all")
    parser.add_argument("--profile", choices=list(PROFILES), default="full")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    basins = list(BASINS) if args.basin == "all" else [args.basin]
    models = ["rf", "gb"] if args.model == "all" else [args.model]
    planned = [args.output_root.resolve() / args.profile / basin / model for basin in basins for model in models]
    if any(path.exists() for path in planned):
        raise FileExistsError("A requested run output already exists; no models were run")
    for basin, model in [(b, m) for b in basins for m in models]:
        print(f"Run {args.profile} {basin}/{model}", flush=True)
        result = run_model(args.input_root, args.output_root, basin, model, args.profile, args.jobs)
        print(json.loads((result / "metrics.json").read_text())["test_metrics"], flush=True)
    return 0
