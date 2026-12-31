# Scientific data archive

This archive contains the inputs needed to rebuild the derived modeling tables for both basins:

- `code_python/Torobamba/data/RESULTADOS MUESTREO TOROBAMBA.xlsx`: measured organic carbon (%), bulk density, sample ID and coordinates (100 sites).
- `code_python/Coata/data/RESULTADOS COATA ILLPA 11.03.xlsx`: same source variables (the 96 modeling sites with IDs 1–96).
- `code_python/{Torobamba,Coata}/data/borde_uh.shp` and `uh_bcoata_utm.shp` with their sidecars: study-area boundaries.
- `code_python/Torobamba/cov_torobamba/*.tif` and `code_python/Coata/cov_coata/*.tif`: 21 current environmental covariates per basin. Their sources, processing dates, and original GEE recipes are not all present in the workspace; these files are the available processed layers.
- Historical `soil_table_*.csv` files retained as targets for numerical comparison, not as the original measurements.
- `reproducibility/DATA_README.md` and `data-manifest.json` generated at packaging.

The archived data are unchanged for software v1.0.1. The preferred layout
for a fresh checkout is an ignored `data/raw` directory, or a separate
extraction directory. Generated tables and provenance go to `data/derived/`.

The covariate files are the current processed versions. Historical tables and rasters have documented differences for some Coata covariates; reproducing those historical inputs exactly is separate from executing the current pipeline. See the repository README and `reproducibility/audit.md`.

The data and companion code are released under the MIT License. The data have known institutional and location context. Before public deposit, the authors should confirm that disclosure of coordinates, village/locality fields, and covariates is authorized under their agreements and applicable data policies. No unpublished raw laboratory sheets or private metadata are added by this package.

## Using this archive with the companion repository

The archive filename is `socs-andean-basins-v1.0.0-data.tar.gz`. Download the
[dataset from Zenodo](https://doi.org/10.5281/zenodo.25803315).
From the repository root, the portable Python 3.12 launcher verifies the
archive checksum, extracts it to a fresh directory and checks its internal
manifest without overwriting files:

```bash
python scripts/workflow.py setup-python
python scripts/workflow.py extract-data --archive "/path/to/socs-andean-basins-v1.0.0-data.tar.gz"
python scripts/workflow.py prepare
python scripts/workflow.py test-python
```

Use `py -3.12` on Windows if Python is not already on PATH, or `python3.12`
on macOS/Linux. For an external extraction location, add the same
`--input-root "/path/to/extracted-data"` to extract-data, verify-data,
prepare and test. Existing extraction directories can be checked using
`verify-data`. For original Linux reference execution, see the README.

The SHA-256 is pinned for the archived v1.0.0 data:
`f1bb6215732cd8443abea172b988b12a549ea45e6710aab419318644a73e71ac`.
`data-manifest.json` inside the archive records each member's byte size
and SHA-256. Keep the original data archive intact; software changes
do not require republishing the dataset.
