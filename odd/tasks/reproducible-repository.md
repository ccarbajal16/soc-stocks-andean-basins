# Reproducible soil-carbon repository
Local reproducible modeling and publication-ready packaging; branch `feat/reproducible-pipeline` (to initialize). Delivery: ask-on-risk; no remote publishing.
Checks: Python unit/integration tests, original-data numerical checks, actual model runs and R checks; commands finalized after environment inspection.

## Specs
S1. "Me avisas cuando terminas de generar el repositorio para tener un flujo reproducible"
S2. "Necesito preparar un repositorio con una versión reproducible a partir de los datos presentes y que pueda ser subido a mi GitHub y los datos y códigos para que sea reproducible también compartirlo en mi cuenta de Zenodo."
S3. "solo descartar la muestra 97, no es necesario documentar la diferencia explícitamente, lo importante es trabajar con las 96 muestras que indica el artículo."
S4. "necesitas datos para reproducir el modelamiento y que puedan salir resultados similares a los presentados en el artículo."
S5. "ya fueron subidos los datos originales, se ubican dentro de las carpetas denominadas \"Data\" para cada cuenca."

## Tasks
T1 | S1,S3,S5 | parent then worker: normalized original data and deterministic Python RF/GB workflow | in_progress | commit pending; RED/GREEN pending.
T2 | S1,S4 | worker: runnable R GWR/GWRC/kriging workflow with historical evaluation explicitly labeled | in_progress | commit pending; checks pending.
T3 | S1,S2,S4 | parent: portable data/code packaging, documentation, environment integration and numerical comparison | pending | commit pending; checks pending.
T4 | S1-S5 | parent + independent verifier: clean execution, native review where due, final evidence | pending | commit pending; checks pending.

## Log
L1. User request: "Me avisas cuando terminas de generar el repositorio para tener un flujo reproducible"
L2. Prior requirements are quoted in S2-S5. Original inputs and historical results remain untouched; Coata modeling uses IDs1..96 and Torobamba IDs1..100. No upload, remote creation, Zenodo deposition, or license grant is authorized. Existing publication metrics are comparison targets, never values to force.
L3. Existing audit is docs/AUDITORIA_REPRODUCIBILIDAD.md. Original XLSX stocks reproduce CSVs (Torobamba two-decimal rounding, Coata full precision). Existing Python and R workflows contain version/path issues; deps not yet installed. New outputs must be separate from originals.
L5. Baseline Git commit9afb934 created, feature branch active. Python .venv installed and pip check/imports pass; complete requirements.lock.txt captured. Original scientific files hashed to outputs/audit/originals.sha256. Python worker myadxnju-6-mrq7 and R worker myadxnjy-7-ychy launched with contract odd/tasks/data-contract.md. Initial R conda solve failed (r-gwmodel/r-spgwr absent); install binary dependencies then compile only these sources locally. No system packages changed.
L4. Large/resumable work: environment installation, model execution and portable packaging require durable state. Expected authored change ~1500-2500 lines; local slices: data/ML, R spatial, integration/docs. Parallel writer trigger: independent Python and R implementations with explicit tabular contract and disjoint surfaces, each several files. Risk: item5 (new runtime dependency setup). No shared legacy implementation is edited.
