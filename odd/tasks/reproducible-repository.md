# Reproducible soil-carbon repository
Local reproducible modeling and publication-ready packaging; branch `feat/reproducible-pipeline`. Delivery: ask-on-risk; no remote publishing.
Checks: Python unit/integration tests, original-data numerical checks, actual model runs and R checks; commands finalized after environment inspection.

## Specs
S1. "Me avisas cuando terminas de generar el repositorio para tener un flujo reproducible"
S2. "Necesito preparar un repositorio con una versión reproducible a partir de los datos presentes y que pueda ser subido a mi GitHub y los datos y códigos para que sea reproducible también compartirlo en mi cuenta de Zenodo."
S3. "solo descartar la muestra 97, no es necesario documentar la diferencia explícitamente, lo importante es trabajar con las 96 muestras que indica el artículo."
S4. "necesitas datos para reproducir el modelamiento y que puedan salir resultados similares a los presentados en el artículo."
S5. "ya fueron subidos los datos originales, se ubican dentro de las carpetas denominadas \"Data\" para cada cuenca."

## Tasks
T1 | S1,S3,S5 | parent then worker: normalized original data and deterministic Python RF/GB workflow | done | commit 19d9e2f; 12 Python/packaging tests; original stocks match CSVs; full RF/GB real runs completed for both basins (4m20s).
T2 | S1,S4 | worker: runnable R GWR/GWRC/kriging workflow with historical evaluation explicitly labeled | done | commit 19d9e2f; synthetic GWR/GWRC/kriging raster test; real tabular runs completed for both basins. Full-resolution real raster generation is provided but not completed in this session.
T3 | S1,S2,S4 | parent: portable data/code packaging, documentation, environment integration and numerical comparison | done | commits 19d9e2f,901a3da; setup rerun passes; code/data archives built with verified member checksums; comparison output records differences and not_run entries.
T4 | S1-S5 | parent + independent verifier: clean execution, native review where due, final evidence | blocked | tests and package integrity pass; independent verifier unavailable (provider quota); native review blocked because review-risk routing model is not configured (user configuration).

## Log
L1. User request: "Me avisas cuando terminas de generar el repositorio para tener un flujo reproducible"
L2. Prior requirements are quoted in S2-S5. Original inputs and historical results remain untouched; Coata modeling uses IDs1..96 and Torobamba IDs1..100. No upload, remote creation, Zenodo deposition, or license grant is authorized. Existing publication metrics are comparison targets, never values to force.
L3. Existing audit is docs/AUDITORIA_REPRODUCIBILIDAD.md. Original XLSX stocks reproduce CSVs (Torobamba two-decimal rounding, Coata full precision). Existing Python and R workflows contain version/path issues; deps not yet installed. New outputs must be separate from originals.
L5. Baseline Git commit9afb934 created, feature branch active. Python .venv installed and pip check/imports pass; complete requirements.lock.txt captured. Original scientific files hashed to outputs/audit/originals.sha256. Python worker myadxnju-6-mrq7 and R worker myadxnjy-7-ychy launched with contract odd/tasks/data-contract.md. Initial R conda solve failed (r-gwmodel/r-spgwr absent); install binary dependencies then compile only these sources locally. No system packages changed.
L7. Delivery slices: implementation and tests 19d9e2f; portable archive correction 901a3da; task evidence cf54b20. Total authored implementation ~1830 lines exceeds the ~400-line advisory heuristic; kept as coherent code/tests/docs and recorded here without splitting history.
L4. Large/resumable work: environment installation, model execution and portable packaging require durable state. Expected authored change ~1500-2500 lines; local slices: data/ML, R spatial, integration/docs. Parallel writer trigger: independent Python and R implementations with explicit tabular contract and disjoint surfaces, each several files. Risk: item5 (new runtime dependency setup). No shared legacy implementation is edited.
L6. Implementation committed in 19d9e2f and 901a3da. Full historical-grid RF/GB runs completed: Torobamba RF RMSE29.2899/MAE26.2104/R2.11285, GB30.6703/27.5710/.02726; Coata RF14.1914/13.1465/-.00890, GB16.0235/14.7629/-.28621. Published targets are recorded separately with differences; no forcing. Real spatial tabular fits completed for both basins (GWR/GWRC bandwidths and metrics). Real full-resolution R raster run was attempted and stopped due cost; synthetic raster covers execution of both methods and kriging. Setup rerun passes. Archives verified: data 58 members plus manifest (296 MiB), code archive 42 members. Native review inspected started lineage review-5eabe7fd793722fa then blocked reviewer-config-invalid (missing review-risk routing model; user config); independent verifier unavailable due provider quota. These are reported as unavailable proof, not repository failures.
