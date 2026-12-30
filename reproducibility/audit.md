# Scope and provenance audit

This repository separates a runnable, deterministic implementation of the supplied modeling data from historical reconstruction of every artifact of the article. It was created after auditing the original workspace, the published PDF, Python/R sources, processing archives, geodatabases and GeoTIFFs.

## Verified starting evidence

- Original XLSX workbooks provide organic carbon (%) and bulk density for the 100 Torobamba and 96 Coata modeling sites. Stock values calculated at 30 cm agree with the modeling CSV targets by sample ID and coordinates: Torobamba within two-decimal rounding, Coata at numerical precision. This is covered by tests against immutable originals.
- Each basin has 21 aligned 30 m covariates. CRS checks identify EPSG:32718 (Torobamba) and EPSG:32719 (Coata). Some legacy WKT records lack an authority code but project correctly.
- Original historical outputs and code were moved to the sibling archive `/home/carlos16/Documentos/Repositorios/cos_torobamba_coata_legacy_inputs` on 2026-12-30 after checksum verification. They remain evidence, are not executable repository dependencies, and were not overwritten. The clean Git repository contains only the new workflow; the checksummed data archive supplies portable inputs for execution.

## Source limitations and deliberate choices

- Missing original GEE, cLHS, climate/topography derivation scripts and supplemental material prevent reconstructing the covariates from raw remote products. The repository reproducibly starts at the supplied XLSX and processed rasters.
- Legacy Python and R source versions contain inconsistent aliases, paths and response names, and can overwrite inputs or results. The new implementation uses explicit contracts and fresh output directories rather than modifying them in place.
- Current extracted environmental matrices are used. They are not claimed to be identical to every historical table. For example, stored Coata BSI/SATVI values differ from current extracted raster values at some sites; selection and model outputs therefore record exact hashes and extraction metadata.
- Historical Torobamba spatial metrics have multiple versions. Loose CSVs and the console record differ from article Table 5, while a legacy ZIP contains closely matching versions. New outputs are reported as new runs; exact historical equality requires an explicit environment and numerical tolerance study.
- The legacy Python workflow filters correlation/VIF before splitting and scales before inner cross-validation. The original protocol is retained to make its behavior explicit, while results label that limitation. It is not represented as independent validation.
- Legacy GWR/GWRC/kriging metrics interpolate residuals and evaluate at the same fitted points; Python ML uses a random holdout. R results are explicitly labeled training-site diagnostics and should not be ranked directly against external ML performance.
- Legacy spectral covariates include finite NoData sentinels and out-of-range index values. The new GEOTIFF pipeline uses masks and finite checks; it does not silently reinterpret source covariate validity or assert that source quality is resolved.

## Recommended future scientific work

1. Recover original GEE/cLHS and covariate processing scripts and pin their environment and dates.
2. Build an independent experiment comparing every model under identical spatially blocked and random out-of-sample validation, with preprocessing inside folds.
3. Quantify uncertainty, report sample counts and spatial support, and test simple baseline models before inferring model superiority.
4. Review anomalous spectral values with original band scaling and masks.

These scientific extensions are intentionally kept separate from historical reproduction.
