# Soil organic carbon stock modeling in Andean basins

[![Release v1.0.1](https://img.shields.io/badge/release-v1.0.1-2f6f55)](https://github.com/ccarbajal16/soc-stocks-andean-basins/releases/tag/v1.0.1)
[![Software DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25819740.svg)](https://doi.org/10.5281/zenodo.25819740)
[![Cross-platform CI](https://github.com/ccarbajal16/soc-stocks-andean-basins/actions/workflows/cross-platform.yml/badge.svg?branch=main)](https://github.com/ccarbajal16/soc-stocks-andean-basins/actions/workflows/cross-platform.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

![Scientific workflow schematic showing sampling inputs from the Torobamba and Coata basins, Python and R modeling, and research outputs](docs/readme/workflow.svg)

**[Quick start](#quick-start-native-windows-macos-and-linux)** · **[Original dataset](https://doi.org/10.5281/zenodo.25803315)** · **[Archived software v1.0.1](https://doi.org/10.5281/zenodo.25819740)** · **[Associated article](https://doi.org/10.1016/j.geodrs.2025.e01026)**

Reproducible Python and R workflow for the Torobamba and Coata modeling data associated with *Spatial prediction of soil organic carbon stocks across contrasting Andean basins, Peru* (Geoderma Regional 43, 2025, e01026; doi:10.1016/j.geodrs.2025.e01026).

**Status:** the repository is a fresh, versioned implementation from the supplied inputs. It computes stocks from measured organic carbon and bulk density, prepares deterministic covariate tables, runs the historical Random Forest (RF), Gradient Boosting (GB), Geographically Weighted Regression (GWR), locally compensated GWRC, and residual-kriging workflows, and writes isolated outputs with machine-readable provenance. The original research files are never modified.

## Verified scope

For the archived v1.0.0 release, a clean Git clone with the data archive extracted into its root was checked end to end for preparation of both basins, the four Python original-data checks plus packaging checks (8 passed), and real tabular GWR/GWRC fits for Torobamba and Coata. The derived `sites.csv` and `covariates.csv` files are byte-identical to those used for the completed full RF/GB grid runs, and the tabular spatial metrics match. Thus the data preparation, full RF/GB modeling, and spatial tabular results are verified from the distributable repository and data archive.

The full-resolution real-scale R raster path is implemented and covered by the synthetic GeoTIFF tests (both spatial methods, residual kriging, masking and overwrite protection), but a complete real-scale raster run was not carried through in the authoring session. It is designed for bounded-memory block execution with `--block-rows`; adequate CPU time and RAM are still required, especially for residual kriging over millions of cells. High core counts do not automatically parallelize the R loops. Record elapsed time and memory when running `make spatial-torobamba` / `make spatial-coata` on the target hardware before claiming full-scale raster completion.

## Platform support and reproducibility

Version 1.0.1 adds a shell-independent workflow for native Linux, Windows and macOS.
The historical Linux x86-64 environment (Python 3.12; R 4.4.3) remains the reference
for numerical reproduction of v1.0.0. On native platforms, package builds, R versions,
BLAS, GDAL, GEOS and PROJ can differ, so do not assume bit-for-bit identical maps or scores.
The portable route installs Python from the pinned requirements (Intel macOS uses a
compatible pyproj version) and native R packages from CRAN, recording the actual R versions.

| Native runner | Python 3.12 synthetic tests | R synthetic spatial tests | Original Zenodo data checks |
|---|---|---|---|
| Ubuntu 24.04 x86-64 | 14 passed | Passed | 17 passed |
| Windows Server 2025 x86-64 | 14 passed | Passed | 17 passed |
| macOS 15 Apple Silicon | 14 passed | Passed | Not run |
| macOS 15 Intel | 14 passed | Passed | Not run |

All six jobs in the [cross-platform CI run](https://github.com/ccarbajal16/soc-stocks-andean-basins/actions/runs/52881363246) passed for commit `02ebe8b`. On each native runner the three original-data Python tests are intentionally skipped when the archive is absent; the independent Linux and Windows jobs verify the exact Zenodo archive checksum and manifest, prepare both basins, and pass all 17 Python tests without skips. R checks include synthetic GWR, GWRC, residual kriging and overwrite protection. These results establish native installation and test execution on the listed targets, not full-scale raster or numerical reproduction on all operating systems. See the [latest workflow results](https://github.com/ccarbajal16/soc-stocks-andean-basins/actions/workflows/cross-platform.yml) for subsequent changes. Documentation-only changes to `README.md` or `docs/readme/` do not trigger this workflow; source code, dependencies, tests, and workflow changes still do. Manual workflow runs remain available.

## Using the data archive from Zenodo

Raw data and large raster inputs are intentionally absent from Git. Download
**[socs-andean-basins-v1.0.0-data.tar.gz (309.6 MB)](https://doi.org/10.5281/zenodo.25803315)**
from the public versioned dataset record. The historical
[software v1.0.0](https://doi.org/10.5281/zenodo.25804941) is archived separately.
The [software v1.0.1](https://doi.org/10.5281/zenodo.25819740) is now archived and uses the same unmodified v1.0.0 data archive.

SHA-256: `f1bb6215732cd8443abea172b988b12a549ea45e6710aab419318644a73e71ac`.

Use Python 3.12 to verify and extract the archive into a **fresh** data directory.
The helper verifies the archive SHA-256 and the internal manifest, and refuses
to overwrite existing data. The default `data/raw` is ignored by Git and avoids
overwriting files already tracked in the repository (including its license).

## Quick start (native Windows, macOS and Linux)

Install **Python 3.12** and native **R 4.4.3 or newer**. Make sure Python and
`Rscript` are discoverable on PATH. Internet access and storage for the archive,
uncompressed data, libraries and output rasters are required. On Windows or
macOS, CRAN binaries are preferred; source installation may require Rtools on
Windows or Xcode command-line tools and Fortran on macOS. On Linux, native R
packages may require GDAL, GEOS, PROJ, UDUNITS2, GSL and compiler development
libraries. If these requirements are unavailable, use the reference Linux
route below. Keep environments local to each machine; do not copy `.venv` or
`.Rlibrary` across operating systems or R versions.

**Windows PowerShell** (from the cloned repository):

```powershell
py -3.12 scripts/workflow.py setup
py -3.12 scripts/workflow.py extract-data --archive "C:/path/to/socs-andean-basins-v1.0.0-data.tar.gz"
py -3.12 scripts/workflow.py prepare
py -3.12 scripts/workflow.py test
py -3.12 scripts/workflow.py ml-smoke
py -3.12 scripts/workflow.py spatial-smoke
```

If R is not on PATH, supply its executable explicitly, for example:
`py -3.12 scripts/workflow.py setup-r --rscript "C:/Program Files/R/R-4.4.3/bin/Rscript.exe"`.
Use `--rscript` on subsequent R commands or set the environment variable
`SOCS_RSCRIPT` to that executable. The Python launcher used here is optional
if the `python` command already selects Python 3.12.

**macOS and Linux** (from the cloned repository, with Python 3.12 installed):

```bash
python3.12 scripts/workflow.py setup
python3.12 scripts/workflow.py extract-data --archive "/path/to/socs-andean-basins-v1.0.0-data.tar.gz"
python3.12 scripts/workflow.py prepare
python3.12 scripts/workflow.py test
python3.12 scripts/workflow.py ml-smoke
python3.12 scripts/workflow.py spatial-smoke
```

The launcher creates `.venv` and `.Rlibrary`, and runs the same model entry
points as the original Makefile, without requiring Bash, GNU Make or activation
of a virtual environment. `setup-python`, `setup-r`, `test-python` and `test-r`
can be run separately. The native R route records installed package versions
and session info in `.Rlibrary`; the model run manifests retain environment
provenance. The native R route does not promise the exact Linux package lock.

Once these smoke tests pass, use the same launcher with the following commands
(substitute `py -3.12` on Windows):

```bash
python3.12 scripts/workflow.py ml-full
python3.12 scripts/workflow.py spatial-tables
python3.12 scripts/workflow.py spatial-torobamba
python3.12 scripts/workflow.py spatial-coata
python3.12 scripts/workflow.py compare
```

For data extracted outside the repository, use `--input-root "/path/to/socs-data"`
with `extract-data`, `verify-data`, `prepare` and `test`. Existing extracted data
can be checked with `verify-data`. Derived contracts contain **absolute local
paths** to the rasters and boundary, so regenerate them after moving a checkout
or switching computers. Generated tables and outputs are excluded from Git.

## Reference Linux x86-64 environment

The original pinned Linux environment remains available for reproduction.
Windows users with WSL2 can run this route inside an x86-64 Linux environment;
it is not a native Windows test.

```bash
make setup
python3 scripts/workflow.py extract-data --archive "/path/to/socs-andean-basins-v1.0.0-data.tar.gz"
make prepare INPUT_ROOT=data/raw
make test INPUT_ROOT=data/raw
make ml-smoke
make ml-full
make spatial-smoke
make spatial-tables
make spatial-torobamba
make spatial-coata
make compare
```

The Makefile can also use the original in-place layout (`INPUT_ROOT=.`) from
previous installations; for a fresh checkout prefer `data/raw`.

The full R raster predictions evaluate every valid 30 m cell and can take
substantially longer than synthetic or tabular fits. Use `spatial-tables`
(or `--skip-raster` in the direct R script) for site-level diagnostics;
`--block-rows` bounds memory without changing the model. Completed run directories
are never overwritten. To rerun, choose a new direct `--output-root` / `--output`
or move previous generated outputs, not the original data.

## Inputs and sampling universe

Creates `data/derived/<basin>/`:

| File | Contents |
|---|---|
| `sites.csv` | `sample_id,x,y,SOC_pct,BD_g_cm3,SOCS_calculated_Mg_ha,SOCS_Mg_ha` |
| `covariates.csv` | `sample_id` and 21 raster-derived covariates; joined only by sample ID |
| `rasters.csv` | canonical variable and absolute raster paths for this workspace |
| `metadata.json` | basin, CRS, units, predictors and SHA-256 provenance |

The clean Git repository excludes raw research folders. Extract the checksummed data archive into `data/raw` (or choose an external directory with `--input-root` for the portable launcher or `INPUT_ROOT=...` for Make). Original data are then read from `code_python/Torobamba/data/RESULTADOS MUESTREO TOROBAMBA.xlsx` (IDs 1–100) and `code_python/Coata/data/RESULTADOS COATA ILLPA 11.03.xlsx` (IDs 1–96). Empty formatted spreadsheet rows and non-sampling records are not measurements. The original workbooks remain byte-for-byte intact. Coata bulk density cells stored as decimal-comma text are normalized. Coata organic carbon and density are read from columns D/E and Torobamba from J/L after explicit header validation.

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

`python scripts/workflow.py test` (or `make test` on reference Linux) runs self-contained synthetic checks in a clean checkout; when the data archive is extracted it also verifies original stock identities/tolerances by sample ID and coordinates, finite aligned-data extraction, non-overwriting failure behavior, synthetic RF/GB training and prediction, synthetic GWR/GWRC/kriging on a tiny raster, and checksummed release packaging. Tests write only temporary directories. `pytest` warnings can be disabled with `-q`. Use `SOCS_INPUT_ROOT=/path/to/extracted-data make test` to run the original-data checks without placing raw folders in the repository root.

## Differences from the article and known limits

- Current processed covariates are available; original GEE scripts, cLHS selection code, and supplemental files are not included. Regenerating the covariates from raw satellite/climate products is outside this repository.
- The current Coata BSI/SATVI values in the extracted table differ slightly from stored historical tables, and current Torobamba predictor aliases differ from some legacy R inputs. This release consistently uses one declared current-raster contract and never replaces historical reference outputs.
- The article's spatial workflow uses same-site residual interpolation whereas its ML workflow uses a 20% holdout. Their published metrics are not an apples-to-apples external comparison. Improved spatially or externally validated models belong in a separately versioned analysis, not in this historical reproduction.
- Published R metrics for Torobamba differ from loose current CSV values and match versions stored in a legacy ZIP. This repository generates new results rather than modifying or asserting equality with either version. Any numerical comparison should use explicit tolerances and report differences.
- Values outside physical spectral-index ranges and finite nodata sentinels exist in legacy raster layers. The extraction contract masks the declared/current invalid values and writes provenance; source-quality review is still recommended before inference.
- Code and data are released under the MIT License (see `LICENSE`). The authors still confirm data-disclosure permissions in `reproducibility/DATA_README.md` before public upload. `reproducibility/release_checklist.md` lists remaining release checks.

## GitHub and Zenodo

The code workflow is developed at [GitHub](https://github.com/ccarbajal16/soc-stocks-andean-basins). Cite the exact archived software version used, the unchanged dataset, and the associated article.

| Research object | Persistent DOI |
|---|---|
| Software v1.0.1 (multiplatform) | [10.5281/zenodo.25819740](https://doi.org/10.5281/zenodo.25819740) |
| Software v1.0.0 (historical) | [10.5281/zenodo.25804941](https://doi.org/10.5281/zenodo.25804941) |
| All software versions (concept DOI) | [10.5281/zenodo.25804940](https://doi.org/10.5281/zenodo.25804940) |
| Original dataset v1.0.0 | [10.5281/zenodo.25803315](https://doi.org/10.5281/zenodo.25803315) |
| Associated article (Geoderma Regional) | [10.1016/j.geodrs.2025.e01026](https://doi.org/10.1016/j.geodrs.2025.e01026) |

Raw inputs, derived tables, outputs, environments and release archives remain outside Git. For a clean committed v1.0.1 checkout, run `python scripts/workflow.py release-code` (or `make release` on Linux) to create only the checksummed code archive and release manifest. The 1.0.0 data archive is reused, not repackaged. The published [v1.0.1 release](https://github.com/ccarbajal16/soc-stocks-andean-basins/releases/tag/v1.0.1) and its Zenodo archive refer to the same tested code commit. Documentation updates on `main` do not change that archived release.

Environment and dependency details are in `requirements.lock.txt`, `environment/r-environment.yml`, `environment/r-packages.csv`, and `reproducibility/audit.md`.
