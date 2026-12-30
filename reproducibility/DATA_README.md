# Scientific data archive

This archive contains the inputs needed to rebuild the derived modeling tables for both basins:

- `code_python/Torobamba/data/RESULTADOS MUESTREO TOROBAMBA.xlsx`: measured organic carbon (%), bulk density, sample ID and coordinates (100 sites).
- `code_python/Coata/data/RESULTADOS COATA ILLPA 11.03.xlsx`: same source variables (the 96 modeling sites with IDs 1–96).
- `code_python/{Torobamba,Coata}/data/borde_uh.shp` and `uh_bcoata_utm.shp` with their sidecars: study-area boundaries.
- `code_python/Torobamba/cov_torobamba/*.tif` and `code_python/Coata/cov_coata/*.tif`: 21 current environmental covariates per basin. Their sources, processing dates, and original GEE recipes are not all present in the workspace; these files are the available processed layers.
- Historical `soil_table_*.csv` files retained as targets for numerical comparison, not as the original measurements.
- `reproducibility/DATA_README.md` and `data-manifest.json` generated at packaging.

Extract the archive from the repository root so the `code_python` paths align, then run `make prepare`. The derived tables, original-data checks, and provenance hashes are written under `data/derived/`.

The covariate files are the current processed versions. Historical tables and rasters have documented differences for some Coata covariates; reproducing those historical inputs exactly is separate from executing the current pipeline. See the repository README and `reproducibility/audit.md`.

The data and companion code are released under the MIT License. The data have known institutional and location context. Before public deposit, the authors should confirm that disclosure of coordinates, village/locality fields, and covariates is authorized under their agreements and applicable data policies. No unpublished raw laboratory sheets or private metadata are added by this package.
