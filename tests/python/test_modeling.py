import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

from socs.modeling import json_default, parameter_grid, run_model, select_historical


def contract(tmp_path):
    root = tmp_path / "derived"
    basin = root / "coata"
    basin.mkdir(parents=True)
    rng = np.random.default_rng(7)
    n = 20
    x = rng.uniform(1, 9, n)
    y = rng.uniform(1, 9, n)
    soc = rng.uniform(0.5, 2.5, n)
    bd = rng.uniform(0.8, 1.6, n)
    sites = pd.DataFrame({"sample_id": range(1, n + 1), "x": x, "y": y, "SOC_pct": soc, "BD_g_cm3": bd})
    sites["SOCS_calculated_Mg_ha"] = soc * bd * 30
    sites["SOCS_Mg_ha"] = sites["SOCS_calculated_Mg_ha"]
    sites.to_csv(basin / "sites.csv", index=False)
    names = ["BI2", "BSI", "LS_factor", "N_height", "PLcurv", "PRcurv", "SATVI", "TPI", "TWI", "V_depth"]
    arrays = rng.normal(size=(len(names), 12, 12))
    raster_rows = []
    for name, array in zip(names, arrays):
        path = basin / f"{name}.tif"
        with rasterio.open(path, "w", driver="GTiff", height=12, width=12, count=1, dtype="float32", crs="EPSG:32719", transform=from_origin(0, 12, 1, 1), nodata=-9999) as dst:
            dst.write(array.astype("float32"), 1)
        raster_rows.append({"variable": name, "path": str(path)})
    pd.DataFrame(raster_rows).to_csv(basin / "rasters.csv", index=False)
    covariates = pd.DataFrame({"sample_id": range(1, n + 1)})
    for name, array in zip(names, arrays):
        covariates[name] = array[(y - 1).astype(int), (x - 1).astype(int)]
    covariates.to_csv(basin / "covariates.csv", index=False)
    boundary = basin / "boundary.gpkg"
    gpd.GeoDataFrame(geometry=[box(0, 0, 12, 12)], crs="EPSG:32719").to_file(boundary, driver="GPKG")
    (basin / "metadata.json").write_text(json.dumps({"schema_version": 1, "basin": "coata", "target": "SOCS_Mg_ha", "epsg": 32719, "predictors": names, "boundary_path": str(boundary)}))
    return root


@pytest.mark.parametrize("model", ["rf", "gb"])
def test_smoke_model_artifacts_and_no_overwrite(tmp_path, model):
    root = contract(tmp_path)
    output = run_model(root, tmp_path / "out", "coata", model, "smoke", 1)
    result = json.loads((output / "metrics.json").read_text())
    assert result["basin"] == "coata" and result["model"] == model
    assert result["train_metrics"]["n"] == 16 and result["test_metrics"]["n"] == 4
    assert result["selection"]["protocol"] == "historical_pre_split"
    assert len(result["test_ids"]) == 4 and len(set(result["test_ids"]) | set(result["train_ids"])) == 20
    assert np.isfinite(result["test_metrics"]["RMSE"])
    predictions = pd.read_csv(output / "predictions.csv")
    assert len(predictions) == 20 and predictions.predicted.notna().all()
    with rasterio.open(output / "soc_prediction_masked.tif") as src:
        assert src.crs.to_epsg() == 32719
        assert np.isfinite(src.read(1, masked=True).compressed()).all()
    with pytest.raises(FileExistsError):
        run_model(root, tmp_path / "out", "coata", model, "smoke", 1)


def test_full_grid_numpy_parameters_are_json_serializable():
    grid = parameter_grid("rf", 9, "full")
    assert grid["max_features"].tolist() == [3, 5, 7, 9]
    assert json.loads(json.dumps(grid, default=json_default))["max_features"] == [3, 5, 7, 9]
    assert len(parameter_grid("gb", 9, "full")["max_depth"]) == 3


def test_selection_order_is_explicit():
    rng = np.random.default_rng(2)
    data = pd.DataFrame({name: rng.normal(size=30) for name in ["a", "b", "c", "d"]})
    data["b"] = data["a"]
    selected, details = select_historical(data)
    assert details["source_order"] == ["a", "b", "c", "d"]
    assert "b" in details["dropped_correlation"] and "b" not in selected.columns
