"""Validate original soil tables and extract the documented modeling contract."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import tempfile

import numpy as np
import openpyxl
import pandas as pd
import rasterio

BASINS = {"torobamba": (32718, "Torobamba"), "coata": (32719, "Coata")}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def number(value, label: str) -> float:
    try:
        result = float(str(value).strip().replace(",", ".")) if value is not None else math.nan
    except ValueError as exc:
        raise ValueError(f"Invalid number for {label}: {value!r}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Non-finite value for {label}: {value!r}")
    return result


def read_original_sites(input_root: Path, basin: str) -> tuple[pd.DataFrame, dict]:
    """Read the two distinct workbook layouts explicitly, never empty formatted rows."""
    if basin not in BASINS:
        raise ValueError(f"Unknown basin: {basin}")
    epsg, folder = BASINS[basin]
    directory = input_root / "code_python" / folder / "data"
    if basin == "torobamba":
        path = directory / "RESULTADOS MUESTREO TOROBAMBA.xlsx"
        # Header is row 1; measured organic carbon (not total C) is column J.
        layout = (1, 2, 101, [0, 4, 5, 9, 11], ["sample_id", "x", "y", "SOC_pct", "BD_g_cm3"])
        expected = ["MUESTRA", "Este ", "Norte", "Carbono Orgánico (%)", "Densidad Aparente gr/cm3"]
        include_max = 100
    else:
        path = directory / "RESULTADOS COATA ILLPA 11.03.xlsx"
        # Header is row 1, an empty formatted row follows; selected modeling IDs are 1..96.
        layout = (1, 3, 99, [0, 5, 6, 3, 4], ["sample_id", "x", "y", "SOC_pct", "BD_g_cm3"])
        expected = ["ID", "Este", "Norte", "Carbono Orgánico (%)", "Densidad aparente "]
        include_max = 96
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["Hoja1"]
        header, first, last, columns, names = layout
        actual = [sheet.cell(header, column + 1).value for column in columns]
        if actual != expected:
            raise ValueError(f"Unexpected workbook layout in {path}: {actual!r}")
        records = []
        for row in sheet.iter_rows(min_row=first, max_row=last, values_only=True):
            if all(value is None or str(value).strip() == "" for value in row):
                continue
            sample_id = int(number(row[0], "sample ID"))
            if sample_id > include_max:
                continue
            record = {"sample_id": sample_id}
            for key, col in zip(names[1:], columns[1:]):
                record[key] = number(row[col], key)
            if record["SOC_pct"] <= 0 or record["BD_g_cm3"] <= 0:
                raise ValueError(f"Non-positive soil measurement for {basin} ID {sample_id}")
            records.append(record)
    finally:
        workbook.close()
    sites = pd.DataFrame.from_records(records, columns=names)
    expected_ids = list(range(1, include_max + 1))
    if sites["sample_id"].tolist() != expected_ids:
        raise ValueError(f"Expected unique ordered sample IDs 1..{include_max} in {basin}")
    if sites.duplicated(["x", "y"]).any():
        raise ValueError(f"Duplicated sample coordinates in {basin}")
    sites["SOCS_calculated_Mg_ha"] = sites["SOC_pct"] * sites["BD_g_cm3"] * 30.0
    sites["SOCS_Mg_ha"] = sites["SOCS_calculated_Mg_ha"].round(2) if basin == "torobamba" else sites["SOCS_calculated_Mg_ha"]
    provenance = {"workbook": str(path), "sha256": sha256(path), "layout": "fixed columns validated by explicit header", "excluded_max_id": 97 if basin == "coata" else None}
    return sites, provenance


def extract_covariates(sites: pd.DataFrame, input_root: Path, basin: str, epsg: int) -> tuple[pd.DataFrame, list[dict]]:
    _, folder = BASINS[basin]
    source = input_root / "code_python" / folder / ("cov_torobamba" if basin == "torobamba" else "cov_coata")
    rasters = sorted(source.glob("*.tif"), key=lambda item: item.name)
    if not rasters:
        raise ValueError(f"No covariates found in {source}")
    coords = list(zip(sites["x"].tolist(), sites["y"].tolist()))
    out = sites[["sample_id"]].copy()
    manifest = []
    for raster_path in rasters:
        with rasterio.open(raster_path) as src:
            if src.crs is None or src.crs.to_epsg() != epsg:
                raise ValueError(f"CRS mismatch for {raster_path}: {src.crs}")
            if not (src.transform.is_identity is False and src.transform.b == 0 and src.transform.d == 0 and src.transform.a > 0 and src.transform.e < 0):
                raise ValueError(f"Unsupported raster transform in {raster_path}")
            values = np.array([sample[0] for sample in src.sample(coords)], dtype="float64")
            if not np.isfinite(values).all():
                raise ValueError(f"Missing or non-finite covariate values: {raster_path.name}")
        out[raster_path.stem] = values
        manifest.append({"variable": raster_path.stem, "path": str(raster_path.resolve()), "sha256": sha256(raster_path), "crs": epsg, "shape": [src.height, src.width], "transform": list(src.transform)[:6]})
    return out, manifest


def write_contract_atomically(output: Path, tables: dict[str, pd.DataFrame], metadata: dict) -> None:
    if output.exists():
        raise FileExistsError(f"Output already exists; choose a fresh directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix=f".{output.name}-", dir=output.parent))
    try:
        for filename, table in tables.items():
            table.to_csv(scratch / filename, index=False)
        (scratch / "metadata.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
        scratch.rename(output)
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise


def prepare(input_root: Path, output_root: Path, basin: str) -> Path:
    input_root = input_root.resolve()
    if basin not in BASINS:
        raise ValueError(f"Unknown basin: {basin}")
    epsg, folder = BASINS[basin]
    sites, provenance = read_original_sites(input_root, basin)
    covariates, rasters = extract_covariates(sites, input_root, basin, epsg)
    raster_table = pd.DataFrame([{"variable": item["variable"], "path": item["path"]} for item in rasters])
    boundary = input_root / "code_python" / folder / "data" / ("borde_uh.shp" if basin == "torobamba" else "uh_bcoata_utm.shp")
    if not boundary.is_file():
        raise FileNotFoundError(boundary)
    metadata = {
        "schema_version": 1, "basin": basin, "epsg": epsg, "depth_cm": 30,
        "target": "SOCS_Mg_ha", "stock_unit": "Mg/ha", "SOC_unit": "%", "BD_unit": "g/cm3",
        "boundary_path": str(boundary.resolve()), "boundary_sha256": sha256(boundary),
        "rounding": "two decimals for Torobamba historical target only" if basin == "torobamba" else "full precision for Coata historical target",
        "n_sites": len(sites), "predictors": [item["variable"] for item in rasters],
        "raster_sources": rasters, "provenance": provenance, "contract": "odd/tasks/data-contract.md",
    }
    output = output_root.resolve() / basin
    write_contract_atomically(output, {"sites.csv": sites, "covariates.csv": covariates, "rasters.csv": raster_table}, metadata)
    return output


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, required=True, help="Original research workspace root")
    parser.add_argument("--output-root", type=Path, required=True, help="Fresh derived-data root")
    parser.add_argument("--basin", choices=["torobamba", "coata", "all"], default="all")
    args = parser.parse_args(argv)
    basins = list(BASINS) if args.basin == "all" else [args.basin]
    if any((args.output_root.resolve() / basin).exists() for basin in basins):
        raise FileExistsError(f"A requested derived basin already exists under {args.output_root}; no outputs changed")
    for basin in basins:
        print(f"Prepared {basin}: {prepare(args.input_root, args.output_root, basin)}")
    return 0
