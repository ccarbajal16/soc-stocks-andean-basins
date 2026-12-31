# Public CLI tests; all generated state is outside the repository.
local({
  scratch <- tempfile("spatial-tests-")
  dir.create(scratch)
  on.exit(unlink(scratch, recursive = TRUE), add = TRUE)
  runner <- normalizePath("scripts/run_spatial.R", mustWork = FALSE)
  rscript <- file.path(R.home("bin"), if (.Platform$OS.type == "windows") "Rscript.exe" else "Rscript")
  invoke <- function(args) {
    out <- file.path(scratch, "stdout"); err <- file.path(scratch, "stderr")
    status <- system2(rscript, c("--vanilla", shQuote(runner), shQuote(args)), stdout = out, stderr = err)
    list(status = status, out = readLines(out, warn = FALSE), err = readLines(err, warn = FALSE))
  }
  result <- invoke("--help")
  stopifnot(result$status == 0L, any(grepl("--profile", result$out)), length(result$err) == 0L)
  result <- invoke(c("--unknown", "x"))
  stopifnot(result$status == 1L, identical(result$out, character()),
            identical(result$err, "Error: Unknown option: --unknown"))
  cat("PASS: help and unknown-option rejection\n")
})
# Synthetic contract: exercises both spatial methods and residual kriging on a tiny raster.
local({
  proj <- normalizePath(file.path(dirname(dirname(R.home())), "share", "proj"), mustWork = FALSE)
  if (dir.exists(proj)) Sys.setenv(PROJ_DATA = proj, PROJ_LIB = proj)
  suppressPackageStartupMessages({library(terra); library(sf); library(jsonlite)})
  scratch <- tempfile("spatial-synthetic-"); dir.create(scratch)
  on.exit(unlink(scratch, recursive = TRUE), add = TRUE)
  input <- file.path(scratch, "coata"); dir.create(input)
  set.seed(42)
  names <- c("BSI", "LS_factor", "N_height", "PLcurv", "PRcurv", "SATVI", "TPI", "TWI", "V_depth")
  x <- rep(1:10, each = 10)[1:96]; y <- rep(1:10, times = 10)[1:96]
  design <- data.frame(sample_id = 1:96, x = x + 0.1, y = y + 0.1)
  template <- rast(nrows = 10, ncols = 10, xmin = 0, xmax = 10, ymin = 0, ymax = 10, crs = "EPSG:32719")
  paths <- character()
  for (j in seq_along(names)) {
    values <- outer(1:10, 1:10, function(i, k) sin(i * (j + 1) / 5) + cos(k * (j + 2) / 7) + i / 10)
    r <- template; values(r) <- as.vector(t(values))
    path <- file.path(input, paste0(names[j], ".tif")); writeRaster(r, path, overwrite = TRUE)
    paths <- c(paths, path)
    design[[names[j]]] <- values[cbind(10 - y + 1, x)]
  }
  design$SOC_pct <- plogis(design$BSI + design$SATVI) + 0.5
  design$BD_g_cm3 <- 1 + abs(design$TWI) / 20
  design$SOCS_calculated_Mg_ha <- design$SOCS_Mg_ha <- design$SOC_pct * design$BD_g_cm3 * 30
  write.csv(design, file.path(input, "sites.csv"), row.names = FALSE)
  write.csv(design[c("sample_id", names)], file.path(input, "covariates.csv"), row.names = FALSE)
  write.csv(data.frame(variable = names, path = normalizePath(paths)), file.path(input, "rasters.csv"), row.names = FALSE)
  boundary <- file.path(input, "boundary.gpkg")
  st_write(st_sf(geometry = st_sfc(st_polygon(list(rbind(c(2.75,2.75),c(7.25,2.75),c(7.25,7.25),c(2.75,7.25),c(2.75,2.75)))), crs = 32719)), boundary, quiet = TRUE)
  writeLines(toJSON(list(schema_version = 1, basin = "coata", epsg = 32719, target = "SOCS_Mg_ha", predictors = names, boundary_path = normalizePath(boundary)), auto_unbox = TRUE), file.path(input, "metadata.json"))
  runner <- normalizePath("scripts/run_spatial.R")
  rscript <- file.path(R.home("bin"), if (.Platform$OS.type == "windows") "Rscript.exe" else "Rscript")
  out_root <- file.path(scratch, "outputs")
  result <- system2(rscript, c("--vanilla", shQuote(runner), "--input", shQuote(input), "--output", shQuote(file.path(out_root, "run")), "--method", "all", "--profile", "smoke", "--block-rows", "5"), stdout = TRUE, stderr = TRUE)
  status <- attr(result, "status"); if (is.null(status)) status <- 0L
  if (status != 0L) stop(paste(result, collapse = "\n"))
  run <- file.path(out_root, "run")
  expected <- c("gwr_predictions.csv", "gwrc_predictions.csv", "gwr_metrics.csv", "gwrc_metrics.csv", "gwr_adjusted.tif", "gwrc_adjusted.tif", "gwr_unadjusted.tif", "gwrc_unadjusted.tif", "run_manifest.json")
  stopifnot(all(file.exists(file.path(run, expected))))
  for (method in c("gwr", "gwrc")) {
    p <- read.csv(file.path(run, paste0(method, "_predictions.csv")))
    stopifnot(nrow(p) == 96, all(is.finite(p$predicted)), all(is.finite(p$adjusted_prediction)))
    s <- fromJSON(file.path(run, paste0(method, "_summary.json")))
    stopifnot(s$not_independent, s$evaluation == "training_site_diagnostics_with_residual_interpolation_at_same_sites")
    r <- rast(file.path(run, paste0(method, "_adjusted.tif")))
    stopifnot(any(is.finite(values(r))), any(is.na(values(r))))
  }
  again <- system2(rscript, c("--vanilla", shQuote(runner), "--input", shQuote(input), "--output", shQuote(run), "--method", "gwr", "--profile", "smoke"), stdout = TRUE, stderr = TRUE)
  stopifnot(!is.null(attr(again, "status")), attr(again, "status") == 1L, any(grepl("already exists", again)))
  cat("PASS: synthetic GWR, GWRC, residual kriging and overwrite protection\n")
})
