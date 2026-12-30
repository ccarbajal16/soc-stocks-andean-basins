# Data contract v1 (implementation agreement)

Preparation: `PYTHONPATH=src .venv/bin/python -m socs prepare --input-root . --output-root data/derived --basin all`.
ML: same entry point `ml --input-root data/derived --output-root outputs/ml --basin all --model all --profile full --jobs 2` (smoke is also supported, never equivalent to full).
Spatial: `.Renv/bin/Rscript --vanilla scripts/run_spatial.R --input data/derived/torobamba --output outputs/spatial/torobamba --method all --profile full`.

Each lower-case basin directory contains:
- `sites.csv`: sample_id (integer), x, y, SOC_pct, BD_g_cm3, SOCS_Mg_ha (historical modeling target), SOCS_calculated_Mg_ha (unrounded product). Torobamba target rounded to2 decimals; Coata unrounded. Exact IDs1..100 and1..96 respectively.
- `covariates.csv`: sample_id plus21 covariates using TIFF stems, finite values, extracted from current Python rasters. Join to sites by sample_id explicitly. No row-order or response joins.
- `rasters.csv`: variable,path. Paths absolute resolved at prepare time from supplied input-root; prepare is rerun after relocation. Canonical alphabetical order.
- `metadata.json`: schema_version=1, basin (lower case), epsg integer, depth_cm=30, target='SOCS_Mg_ha', source hashes, units, boundary_path (absolute shapefile path). Expected EPSG torobamba32718/coata32719.

Original inputs are at `<input-root>/code_python/{Torobamba,Coata}/data/` (XLSX and soil_table historical CSV, boundary shapefile), and `cov_torobamba/` or `cov_coata/`. Never write to original inputs. New derived data and runs must be validated before export; reject existing completed output directories unless explicit overwrite flag (no destructive recursive delete). Inputs cannot overlap outputs.

R paper predictor order (do not use response to select): torobamba BI2,BSI,LS_factor,N_height,PLcurv,PRcurv,SATVI,TPI,V_depth; coata BSI,LS_factor,N_height,PLcurv,PRcurv,SATVI,TPI,TWI,V_depth. Metadata in each run must state current-raster extraction, not historical selected CSV identity. Optional historical matrix can be future extension; don't mislabel.

All outputs declare protocol/profile/seed/dependencies; metrics include sample counts, RMSE/MAE/R2 and evaluation type (ML holdout vs spatial training sites). Smoke output cannot overwrite/mix with full output; include profile subdirectory. ML full grids match original scripts. R full produces fitted sites and full-resolution masked GWR/GWRC with residual-kriging outputs. No identical-to-paper claims without numerical proof.

Workers own their unit docs/tests as assigned; parent owns this contract, integration README/pyproject/Makefile/dependency locks and packaging. Workers must report interface changes before making incompatible choices. Approximately400 authored lines per work unit is guidance, not a reason to omit scientific correctness, tests or documentation.
