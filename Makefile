SHELL := /bin/bash
INPUT_ROOT ?= .
PYTHON := PYTHONPATH=src .venv/bin/python
RSCRIPT := PROJ_DATA="$(CURDIR)/.Renv/share/proj" .Renv/bin/Rscript --vanilla

.PHONY: setup prepare test ml-smoke ml-full spatial-smoke spatial-tables spatial-torobamba spatial-coata compare clean-generated release

setup:
	bash scripts/setup_environment.sh

verify-data:
	.venv/bin/python scripts/verify_data.py --root "$(INPUT_ROOT)"

prepare:
	$(PYTHON) -m socs prepare --input-root "$(INPUT_ROOT)" --output-root data/derived --basin all

test:
	SOCS_INPUT_ROOT="$(INPUT_ROOT)" $(PYTHON) -m pytest -q
	$(RSCRIPT) tests/r/test_spatial.R

ml-smoke:
	$(PYTHON) -m socs ml --input-root data/derived --output-root outputs/ml --basin all --model all --profile smoke --jobs 1

ml-full:
	$(PYTHON) -m socs ml --input-root data/derived --output-root outputs/ml --basin all --model all --profile full --jobs 1

spatial-smoke:
	$(RSCRIPT) tests/r/test_spatial.R

spatial-tables:
	$(RSCRIPT) scripts/run_spatial.R --input data/derived/torobamba --output outputs/spatial-tables/torobamba --method all --profile full --skip-raster
	$(RSCRIPT) scripts/run_spatial.R --input data/derived/coata --output outputs/spatial-tables/coata --method all --profile full --skip-raster

spatial-torobamba:
	$(RSCRIPT) scripts/run_spatial.R --input data/derived/torobamba --output outputs/spatial/torobamba --method all --profile full

spatial-coata:
	$(RSCRIPT) scripts/run_spatial.R --input data/derived/coata --output outputs/spatial/coata --method all --profile full

compare:
	.venv/bin/python scripts/compare_results.py

release:
	.venv/bin/python scripts/package_release.py --root . --version 1.0.1 --skip-data
