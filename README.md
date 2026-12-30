# Soil organic carbon stock modeling in Andean basins

Reproducible Python and R workflow for the Torobamba and Coata modeling data associated with *Spatial prediction of soil organic carbon stocks across contrasting Andean basins, Peru* (Geoderma Regional 43, 2025, e01026; doi:10.1016/j.geodrs.2025.e01026).

**Status:** the repository is a fresh, versioned implementation from the supplied inputs. It computes stocks from measured organic carbon and bulk density, prepares deterministic covariate tables, runs the historical Random Forest (RF), Gradient Boosting (GB), Geographically Weighted Regression (GWR), locally compensated GWRC, and residual-kriging workflows, and writes isolated outputs with machine-readable provenance. The original research files are never modified.

## Verified scope

A clean Git clone with the data archive extracted into its root was checked end to end for preparation of both basins, the four Python original-data checks plus packaging checks (8 passed), and real tabular GWR/GWRC fits for Torobamba and Coata. The derived `sites.csv` and `covariates.csv` files are byte-identical to those used for the completed full RF/GB grid runs, and the tabular spatial metrics match. Thus the data preparation, full RF/GB modeling, and spatial tabular results are verified from the distributable repository and data archive.

The full-resolution real-scale R raster path is implemented and covered by the synthetic GeoTIFF tests (both spatial methods, residual kriging, masking and overwrite protection), but a complete real-scale raster run was not carried through in the authoring session. It is designed for bounded-memory block execution with `--block-rows`; adequate CPU time and RAM are still required, especially for residual kriging over millions of cells. High core counts do not automatically parallelize the R loops. Record elapsed time and memory when running `make spatial-torobamba` / `make spatial-coata` on the target hardware before claiming full-scale raster completion.

## Using the data archive from Zenodo

Raw data and large raster inputs are intentionally absent from Git. Version 1.0.0 is distributed as `socs-andean-basins-v1.0.0-data.tar.gz` with the Zenodo dataset record. The repository release archives are local/generated and are not committed to Git; GitHub users should obtain the dataset from Zenodo. The version 1.0.0 dataset is archived at **[https://doi.org/10.5281/zenodo.25803315](https://doi.org/10.5281/zenodo.25803315)**. The archived software release is available at **[https://doi.org/10.5281/zenodo.25804941](https://doi.org/10.5281/zenodo.25804941)**.

From a fresh clone of this repository:

```bash
# Download the dataset file from its Zenodo record, then verify this v1.0.0 checksum:
printf '%s  %s\n' \
  'f1bb6215732cd8443abea172b988b12a549ea45e6710aab419318644a73e71ac' \
  'socs-andean-basins-v1.0.0-data.tar.gz' | sha256sum -c -

# Extract the 61 files into the repository root and validate their internal manifest:
tar -xzf /path/to/socs-andean-basins-v1.0.0-data.tar.gz -C .
.venv/bin/python scripts/verify_data.py --root .

# Create environments if not already present, then prepare both basins:
make setup
make prepare
make test
```

To keep raw folders outside the repository instead, extract elsewhere and pass its path:

```bash
mkdir -p /path/to/socs-data
tar -xzf /path/to/socs-andean-basins-v1.0.0-data.tar.gz -C /path/to/socs-data
.venv/bin/python scripts/verify_data.py --root /path/to/socs-data
make prepare INPUT_ROOT=/path/to/socs-data
SOCS_INPUT_ROOT=/path/to/socs-data make test
```

The extraction creates `code_python/` (soil workbooks, boundaries and 21 covariate rasters per basin) and historical stock tables under `code_R/`; these paths are git-ignored. `data-manifest.json` records every member's size and SHA-256, checked by `scripts/verify_data.py` (or `make verify-data` after in-place extraction). Generated tables and runs go to `data/derived/` and `outputs/`, also ignored by Git. To recreate version 1.0.0 artifacts from a clean commit where the raw inputs are available, run `make release`; this produces the checksummed code and data archives and updates `dist/release-v1.0.0.json`.

## Quick start

Requirements: Linux x86-64, Python 3.12 with `venv`, R 4.4.3, and internet access for initial dependency installation. Python and R libraries stay inside the repository (`.venv`, `.Renv`) and require no administrator access.

```bash
make setup          # only when recreating the environments; existing environments are reused
# Downloaded from the Zenodo record (local maintainers can use the matching dist archive):
tar -xzf /path/to/socs-andean-basins-v1.0.0-data.tar.gz -C .
make prepare        # read original XLSX files and extract 21 current rasters per basin
make test           # Python, packaging and R synthetic-contract tests
make ml-smoke       # short RF/GB run on real data; not the publication grid
make spatial-smoke  # tiny synthetic spatial contract and overfit sanity checks
make ml-full        # complete RF/GB historical grids on real data
make spatial-tables  # fast site fits, metrics and diagnostics without full-resolution rasters
make spatial-torobamba
make spatial-coata
make compare        # compare completed metrics with published Table 5; records missing runs
```

Equivalent direct commands:

```bash
tar -xzf /path/to/socs-andean-basins-v1.0.0-data.tar.gz -C .
PYTHONPATH=src .venv/bin/python -m socs prepare --input-root . --output-root data/derived --basin all
PYTHONPATH=src .venv/bin/python -m socs ml --input-root data/derived --output-root outputs/ml --basin all --model all --profile full --jobs 1
.Renv/bin/Rscript --vanilla scripts/run_spatial.R --input data/derived/torobamba --output outputs/spatial/torobamba --method all --profile full
.Renv/bin/Rscript --vanilla scripts/run_spatial.R --input data/derived/coata --output outputs/spatial/coata --method all --profile full
.Renv/bin/Rscript --vanilla scripts/run_spatial.R --input data/derived/torobamba --output outputs/spatial-tables/torobamba --method all --profile full --skip-raster
```

The full R raster predictions evaluate every valid 30 m cell and can take substantially longer than the synthetic test or tabulated fits. Use `--skip-raster` for site-level checks; use the default full raster path for map generation. `--block-rows` bounds memory without changing the model. Start with a fresh output directory; completed run directories are never overwritten. To rerun, choose another `--output-root`/`--output`.

## Inputs and sampling universe

Creates `data/derived/<basin>/`:

| File | Contents |
|---|---|
| `sites.csv` | `sample_id,x,y,SOC_pct,BD_g_cm3,SOCS_calculated_Mg_ha,SOCS_Mg_ha` |
| `covariates.csv` | `sample_id` and 21 raster-derived covariates; joined only by sample ID |
| `rasters.csv` | canonical variable and absolute raster paths for this workspace |
| `metadata.json` | basin, CRS, units, predictors and SHA-256 provenance |

The clean Git repository excludes raw research folders. Extract the checksummed data archive into the repository root (or pass its extraction directory as `INPUT_ROOT=...` to `make prepare`). Original data are then read from `code_python/Torobamba/data/RESULTADOS MUESTREO TOROBAMBA.xlsx` (IDs 1–100) and `code_python/Coata/data/RESULTADOS COATA ILLPA 11.03.xlsx` (IDs 1–96). Empty formatted spreadsheet rows and non-sampling records are not measurements. The original workbooks remain byte-for-byte intact. Coata bulk density cells stored as decimal-comma text are normalized. Coata organic carbon and density are read from columns D/E and Torobamba from J/L after explicit header validation.

Stock is calculated as:

```text
SOCS (Mg/ha) = SOC (%) × BD (g/cm³ or Mg/m³) × 30 cm
```

`SOCS_calculated_Mg_ha` always retains full precision. `SOCS_Mg_ha` is the modeling target: full precision for Coata, rounded to two decimals for Torobamba to match its historical modeling table. Derived descriptive statistics use these 100 and 96 modeling samples; published article values are comparison references, not hardcoded outputs.

All 21 covariates per basin have a 30 m grid, common alignment and EPSG:32719 (Coata) / EPSG:32718 (Torobamba). The current extracted raster values are used explicitly. Missingness, finite nodata sentinels, CRS and grid geometry are checked. Covariates are extracted in alphabetical order rather than filesystem enumeration order. The original environmental preprocessing (GEE Landsat/Sentinel indices, WorldClim, SRTM/ALOS and cLHS) is not reconstructed here; the supplied processed covariate rasters are the starting data for this release.

## Modeling protocols

### Python RF and GB

`src/socs/modeling.py` implements the historical 80/20 random split (`random_state=123`; Torobamba 80/20, Coata 76/20), correlation `>0.9` filtering and iterative VIF `>=10` removal, and grids:

- RF: 500 trees, `max_features` from `floor(sqrt(p))` to `p` in steps of 2, split [2,5,10], leaf [1,2,4].
- GB: trees [100,200,500], learning rate [0.01,0.1,0.2], depth [3,4,5], split [2,5,10], leaf [1,2,4].

All candidates use five-fold CV on the training portion and `neg_mean_squared_error`. Preprocessing selection is the original pre-split protocol (it uses covariate information across the random split); the scaler is fitted on training before inner CV. This is preserved and labeled in results, not silently presented as leakage-free external validation. The smoke profile uses reduced grids and is an execution check only, never a result comparable to Table 5.

Each full run records split IDs, selected variables and VIF, all CV candidates, best parameters, train/test metrics, fitted model/scaler, point predictions, full and boundary-masked prediction GeoTIFFs. A random holdout is not a spatial validation. Published targets are stored in `reference/article_table5_metrics.csv`; `make compare` writes `outputs/comparison.csv` with `computed`, `published`, `difference`, `comparison_basis`, and an explicit `not_run` status. It never forces a result to match.

### R spatial models and residual kriging

`scripts/run_spatial.R` uses explicit historical predictor order:

- Torobamba: BI2, BSI, LS_factor, N_height, PLcurv, PRcurv, SATVI, TPI, V_depth.
- Coata: BSI, LS_factor, N_height, PLcurv, PRcurv, SATVI, TPI, TWI, V_depth.

GWR uses Gaussian fixed bandwidth selected by CV (`spgwr::gwr.sel`, `gwr`). GWRC uses adaptive bisquare bandwidth, local condition number threshold 25 and lambda adjustment (`GWmodel::bw.gwr.lcr`, `gwr.lcr`). Residual variograms are fitted once with `automap::autofitVariogram`; `gstat::krige` predicts residuals in bounded raster blocks. Predictions are clipped to the basin boundary. All site predictions, metrics, bandwidth, variogram, coefficient diagnostics and provenance are written alongside GeoTIFFs.

The R site metrics are **training-site diagnostics**. Local regression and residual interpolation use the same modeled points, so they cannot be interpreted as independent accuracy estimates or compared directly with the Python 80/20 holdout. At exact sample coordinates, exact residual interpolation can reproduce fitted residuals and produce near-perfect adjusted diagnostics; that is not predictive skill. This distinction is recorded in each `*_summary.json`. `--skip-raster` produces the fast site-level diagnostics and omits full-resolution prediction GeoTIFFs; the default computes them.

## Outputs and verification

```text
data/derived/<basin>/                 validated contract
outputs/ml/<profile>/<basin>/<model>/ metrics.json, cv_results.csv, predictions.csv,
                                      model.joblib, scaler.joblib, rasters, manifest
outputs/spatial/<basin>/              gwr/gwrc predictions, metrics, summaries,
                                      adjusted/unadjusted/kriging rasters
outputs/spatial-tables/<basin>/       tabular spatial diagnostics (--skip-raster)
outputs/audit/originals.sha256        original workspace integrity hashes (local)
dist/                                 release archives and release manifest (ignored by Git)
```

`make test` runs self-contained synthetic checks in a clean checkout; when the data archive is extracted it also verifies original stock identities/tolerances by sample ID and coordinates, finite aligned-data extraction, non-overwriting failure behavior, synthetic RF/GB training and prediction, synthetic GWR/GWRC/kriging on a tiny raster, and checksummed release packaging. Tests write only temporary directories. `pytest` warnings can be disabled with `-q`. Use `SOCS_INPUT_ROOT=/path/to/extracted-data make test` to run the original-data checks without placing raw folders in the repository root.

## Differences from the article and known limits

- Current processed covariates are available; original GEE scripts, cLHS selection code, and supplemental files are not included. Regenerating the covariates from raw satellite/climate products is outside this repository.
- The current Coata BSI/SATVI values in the extracted table differ slightly from stored historical tables, and current Torobamba predictor aliases differ from some legacy R inputs. This release consistently uses one declared current-raster contract and never replaces historical reference outputs.
- The article's spatial workflow uses same-site residual interpolation whereas its ML workflow uses a 20% holdout. Their published metrics are not an apples-to-apples external comparison. Improved spatially or externally validated models belong in a separately versioned analysis, not in this historical reproduction.
- Published R metrics for Torobamba differ from loose current CSV values and match versions stored in a legacy ZIP. This repository generates new results rather than modifying or asserting equality with either version. Any numerical comparison should use explicit tolerances and report differences.
- Values outside physical spectral-index ranges and finite nodata sentinels exist in legacy raster layers. The extraction contract masks the declared/current invalid values and writes provenance; source-quality review is still recommended before inference.
- Code and data are released under the MIT License (see `LICENSE`). The authors still confirm data-disclosure permissions in `reproducibility/DATA_README.md` before public upload. `reproducibility/release_checklist.md` lists remaining release checks.

## GitHub and Zenodo

The code workflow is published at **https://github.com/ccarbajal16/soc-stocks-andean-basins** on the `main` branch. The archived software release has DOI **https://doi.org/10.5281/zenodo.25804941**. The version 1.0.0 dataset has DOI **https://doi.org/10.5281/zenodo.25803315**.

Raw inputs, derived tables, outputs, environments and release archives remain outside Git. To recreate release artifacts from a clean commit where raw inputs are available, run `make release`; this writes the checksummed code and data archives and updates `dist/release-v1.0.0.json`. To archive the software through Zenodo's GitHub integration, connect the repository, create a GitHub release tied to the tested commit, and then add the assigned software DOI to `CITATION.cff` and `.zenodo.json`. Cite the archived software DOI, the archived data DOI and the article together.

Environment and dependency details are in `requirements.lock.txt`, `environment/r-environment.yml`, `environment/r-packages.csv`, and `reproducibility/audit.md`.
