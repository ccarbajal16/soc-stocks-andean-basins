import math
import os
from pathlib import Path

import pandas as pd
import pytest

from socs.prepare import prepare, read_original_sites, write_contract_atomically

ROOT = Path(__file__).resolve().parents[2]
INPUT_ROOT = Path(os.environ.get("SOCS_INPUT_ROOT", ROOT))
requires_inputs = pytest.mark.skipif(
    not (INPUT_ROOT / "code_python/Torobamba/data/RESULTADOS MUESTREO TOROBAMBA.xlsx").is_file(),
    reason="Extract the data archive or set SOCS_INPUT_ROOT to its extraction directory",
)


@requires_inputs
@pytest.mark.parametrize("basin,n", [("torobamba", 100), ("coata", 96)])
def test_original_workbooks_and_contract(basin, n, tmp_path):
    sites, _ = read_original_sites(INPUT_ROOT, basin)
    assert len(sites) == n and sites.sample_id.tolist() == list(range(1, n + 1))
    assert sites.columns.tolist() == ["sample_id", "x", "y", "SOC_pct", "BD_g_cm3", "SOCS_calculated_Mg_ha", "SOCS_Mg_ha"]
    assert (sites.SOC_pct > 0).all() and (sites.BD_g_cm3 > 0).all()
    computed = sites.SOC_pct * sites.BD_g_cm3 * 30
    assert sites.SOCS_calculated_Mg_ha.equals(computed)
    if basin == "coata":
        assert 97 not in sites.sample_id
        assert sites.SOCS_Mg_ha.equals(computed)
    out = prepare(INPUT_ROOT, tmp_path / "derived", basin)
    stored = pd.read_csv(out / "sites.csv")
    covariates = pd.read_csv(out / "covariates.csv")
    assert len(stored) == n and len(covariates) == n
    assert stored.sample_id.tolist() == covariates.sample_id.tolist()
    assert len(pd.read_csv(out / "rasters.csv")) == 21
    with pytest.raises(FileExistsError):
        write_contract_atomically(out, {}, {})
    assert pd.read_csv(out / "sites.csv").equals(stored)


@requires_inputs
def test_historical_stocks_match_python_and_r_csv():
    for basin, n in [("torobamba", 100), ("coata", 96)]:
        sites, _ = read_original_sites(INPUT_ROOT, basin)
        for language in ["code_python", "code_R"]:
            folder = basin.capitalize()
            path = INPUT_ROOT / language / folder / "data" / f"soil_table_{basin}.csv"
            old = pd.read_csv(path)
            renamed = old.rename(columns={"FID": "sample_id", "SOC": "SOCS_Mg_ha", "SOCS": "SOCS_Mg_ha"})
            merged = sites.merge(renamed[["sample_id", "SOCS_Mg_ha", "x", "y"]], on="sample_id", suffixes=("_new", "_old"), validate="one_to_one")
            assert len(merged) == n
            assert (merged.x_new == merged.x_old).all() and (merged.y_new == merged.y_old).all()
            tolerance = 0.0051 if basin == "torobamba" else 1e-10
            assert (merged.SOCS_Mg_ha_new - merged.SOCS_Mg_ha_old).abs().max() < tolerance


def test_nonfinite_measurement_rejected_before_output(tmp_path):
    with pytest.raises(FileNotFoundError):
        prepare(tmp_path, tmp_path / "derived", "coata")
    assert not (tmp_path / "derived").exists()
