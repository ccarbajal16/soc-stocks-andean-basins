#!/usr/bin/env Rscript
# Reproducible GWR/GWRC and residual kriging from the versioned tabular contract.

options(stringsAsFactors = FALSE, warn = 1)
local({
  prefix <- dirname(dirname(R.home()))
  proj <- file.path(prefix, "share", "proj")
  if (dir.exists(proj)) Sys.setenv(PROJ_DATA = proj, PROJ_LIB = proj)
})
suppressPackageStartupMessages({
  library(sp)
  library(spgwr)
  library(GWmodel)
  library(sf)
  library(terra)
  library(gstat)
  library(automap)
  library(jsonlite)
})

fail <- function(message) stop(structure(list(message = message), class = c("cli_error", "error", "condition")))

parse_cli <- function(args) {
  options_seen <- list(input = NULL, output = NULL, method = "all", profile = "full", block_rows = 256L, skip_raster = FALSE)
  while (length(args)) {
    option <- args[[1L]]
    if (option %in% c("-h", "--help")) {
      cat("Usage: run_spatial.R --input DIR --output DIR [--method all|gwr|gwrc] [--profile full|smoke] [--block-rows 256] [--skip-raster]\n")
      cat("GWR: spgwr Gaussian fixed CV bandwidth; GWRC: GWmodel bisquare adaptive, CN 25, lambda adjustment.\n")
      cat("Residual kriging uses automap variogram fitting and gstat prediction on the same training sites.\n")
      cat("Metrics are training-site diagnostics, not independent out-of-sample validation.\n")
      return(NULL)
    }
    if (option == "--skip-raster") { options_seen$skip_raster <- TRUE; args <- args[-1L]; next }
    if (!(option %in% c("--input", "--output", "--method", "--profile", "--block-rows"))) fail(paste("Unknown option:", option))
    if (length(args) < 2L) fail(paste("Missing value for:", option))
    value <- args[[2L]]; args <- args[-c(1L, 2L)]
    options_seen[[gsub("-", "_", sub("^--", "", option))]] <- value
  }
  if (is.null(options_seen$input) || is.null(options_seen$output)) fail("Both --input and --output are required")
  if (!(options_seen$method %in% c("all", "gwr", "gwrc"))) fail("Unknown method")
  if (!(options_seen$profile %in% c("full", "smoke"))) fail("Unknown profile")
  options_seen$block_rows <- suppressWarnings(as.integer(options_seen$block_rows))
  if (is.na(options_seen$block_rows) || options_seen$block_rows < 1L) fail("Invalid --block-rows")
  options_seen
}

metric_values <- function(observed, predicted) {
  error <- observed - predicted
  c(n = length(observed), RMSE = sqrt(mean(error^2)), MAE = mean(abs(error)), R2 = 1 - sum(error^2) / sum((observed - mean(observed))^2))
}

read_contract <- function(input) {
  required <- c("sites.csv", "covariates.csv", "rasters.csv", "metadata.json")
  if (!all(file.exists(file.path(input, required)))) stop("Incomplete derived contract in ", input)
  meta <- jsonlite::fromJSON(file.path(input, "metadata.json"), simplifyVector = TRUE)
  if (meta$schema_version != 1L || meta$target != "SOCS_Mg_ha" || !(meta$basin %in% c("torobamba", "coata"))) stop("Unsupported contract schema")
  sites <- read.csv(file.path(input, "sites.csv"), check.names = FALSE)
  covars <- read.csv(file.path(input, "covariates.csv"), check.names = FALSE)
  rasters <- read.csv(file.path(input, "rasters.csv"), check.names = FALSE)
  if (anyDuplicated(sites$sample_id) || anyDuplicated(covars$sample_id)) stop("Duplicated sample_id")
  needed <- c("sample_id", "x", "y", "SOC_pct", "BD_g_cm3", "SOCS_Mg_ha")
  if (!all(needed %in% names(sites))) stop("Missing site columns")
  if (!all(is.finite(as.matrix(sites[needed]))) || any(sites$BD_g_cm3 <= 0) || any(sites$SOC_pct <= 0)) stop("Non-finite or non-positive soil data")
  tolerance <- if (meta$basin == "torobamba") 0.0051 else 1e-7
  if (max(abs(sites$SOCS_Mg_ha - sites$SOC_pct * sites$BD_g_cm3 * 30)) > tolerance) stop("Stock inconsistent with SOC and BD")
  expected_ids <- seq_len(if (meta$basin == "torobamba") 100L else 96L)
  if (!identical(as.integer(sites$sample_id), expected_ids)) stop("Unexpected sampling universe")
  requested <- if (meta$basin == "torobamba") c("BI2", "BSI", "LS_factor", "N_height", "PLcurv", "PRcurv", "SATVI", "TPI", "V_depth") else c("BSI", "LS_factor", "N_height", "PLcurv", "PRcurv", "SATVI", "TPI", "TWI", "V_depth")
  if (!all(requested %in% names(covars)) || !all(requested %in% rasters$variable)) stop("Required historical predictor missing")
  merged <- merge(sites[needed], covars[c("sample_id", requested)], by = "sample_id", sort = TRUE)
  if (nrow(merged) != nrow(sites) || !all(is.finite(as.matrix(merged[-1])))) stop("Join or finite-value validation failed")
  if (!all(requested %in% unlist(meta$predictors))) stop("Predictor metadata mismatch")
  if (!file.exists(meta$boundary_path)) stop("Boundary file missing")
  list(meta = meta, sites = sites, merged = merged, rasters = rasters, predictors = requested)
}

fit_sites <- function(data, epsg, method, predictors) {
  formula <- as.formula(paste("SOCS_Mg_ha ~", paste(predictors, collapse = " + ")))
  coords <- as.matrix(data[c("x", "y")])
  wkt <- sf::st_crs(epsg)$wkt
  if (method == "gwr") {
    sp_data <- sp::SpatialPointsDataFrame(coords, data[c(predictors, "SOCS_Mg_ha")], proj4string = sp::CRS(wkt))
    bandwidth <- suppressWarnings(spgwr::gwr.sel(formula, data = sp_data, coords = coords, gweight = spgwr::gwr.Gauss, verbose = FALSE))
    fitted <- spgwr::gwr(formula, data = sp_data, coords = coords, bandwidth = bandwidth, gweight = spgwr::gwr.Gauss, hatmatrix = TRUE, predictions = TRUE)
    output <- data.frame(sample_id = data$sample_id, observed = data$SOCS_Mg_ha, predicted = as.numeric(fitted$SDF$pred), residual = data$SOCS_Mg_ha - as.numeric(fitted$SDF$pred), local_R2 = as.numeric(fitted$SDF$localR2))
    return(list(fitted = fitted, fit_data = sp_data, formula = formula, bandwidth = bandwidth, kernel = "gaussian_fixed_cv", predictions = output))
  }
  sf_data <- st_as_sf(data, coords = c("x", "y"), crs = epsg)
  bandwidth <- suppressWarnings(GWmodel::bw.gwr.lcr(formula, data = sf_data, kernel = "bisquare", adaptive = TRUE))
  fitted <- GWmodel::gwr.lcr(formula, data = sf_data, bw = bandwidth, kernel = "bisquare", adaptive = TRUE, lambda.adjust = TRUE, cn.thresh = 25)
  output <- data.frame(sample_id = data$sample_id, observed = data$SOCS_Mg_ha, predicted = as.numeric(fitted$SDF$yhat), residual = as.numeric(fitted$SDF$residual), local_CN = as.numeric(fitted$SDF$Local_CN), local_lambda = as.numeric(fitted$SDF$Local_Lambda))
  list(fitted = fitted, fit_data = sf_data, formula = formula, bandwidth = bandwidth, kernel = "bisquare_adaptive_cv", predictions = output)
}

fit_variogram <- function(residual, data, epsg) {
  if (stats::var(residual) <= 0 || max(abs(residual)) < 1e-10) stop("Residual kriging requires non-zero spatial residual variation")
  sf_points <- st_as_sf(data.frame(x = data$x, y = data$y, residual = residual), coords = c("x", "y"), crs = epsg)
  model <- automap::autofitVariogram(residual ~ 1, sf_points)
  list(sf = sf_points, sp = as(sf_points, "Spatial"), model = model)
}

predict_block <- function(fit, epsg, method, x, y, values, predictors) {
  if (method == "gwr") {
    pt_data <- data.frame(SOCS_Mg_ha = rep(0, length(x)), as.data.frame(values), check.names = FALSE)
    names(pt_data) <- c("SOCS_Mg_ha", predictors)
    fit_points <- sp::SpatialPointsDataFrame(cbind(x, y), pt_data, proj4string = sp::CRS(sf::st_crs(epsg)$wkt))
    predicted <- spgwr::gwr(fit$formula, data = fit$fit_data, bandwidth = fit$bandwidth, gweight = spgwr::gwr.Gauss, fit.points = fit_points, predictions = TRUE)$SDF$pred
    return(as.numeric(predicted))
  }
  pt_data <- data.frame(SOCS_Mg_ha = rep(0, length(x)), as.data.frame(values), check.names = FALSE)
  names(pt_data) <- c("SOCS_Mg_ha", predictors)
  pt_data$x <- x; pt_data$y <- y
  points <- st_as_sf(pt_data, coords = c("x", "y"), crs = epsg)
  local <- GWmodel::gwr.lcr(fit$formula, data = fit$fit_data, bw = fit$bandwidth, kernel = "bisquare", adaptive = TRUE, regression.points = points, lambda.adjust = TRUE, cn.thresh = 25)$SDF
  local_frame <- as.data.frame(local)
  as.numeric(local_frame$Intercept + rowSums(local_frame[, predictors, drop = FALSE] * values))
}

predict_raster <- function(fit, variogram, epsg, method, dataset, output_prefix, block_rows) {
  predictors <- dataset$predictors
  paths <- setNames(dataset$rasters$path, dataset$rasters$variable)[predictors]
  if (any(!file.exists(paths))) stop("A predictor raster path is missing")
  stack <- terra::rast(unname(paths))
  names(stack) <- names(paths)
  template <- terra::rast(paths[[1]])
  if (!isTRUE(sf::st_crs(terra::crs(template)) == sf::st_crs(epsg))) stop("Raster CRS mismatch")
  if (!isTRUE(terra::compareGeom(stack, template, stopOnError = FALSE))) stop("Raster grid mismatch")
  boundary <- terra::vect(dataset$meta$boundary_path)
  if (!isTRUE(sf::st_crs(terra::crs(boundary)) == sf::st_crs(epsg))) stop("Boundary CRS mismatch")
  raw <- terra::rast(template); residual <- raw; variance <- raw
  terra::values(raw) <- NA_real_; terra::values(residual) <- NA_real_; terra::values(variance) <- NA_real_
  nrows <- terra::nrow(template); ncols <- terra::ncol(template)
  terra::readStart(stack)
  on.exit(terra::readStop(stack), add = TRUE)
  for (start in seq(1L, nrows, by = block_rows)) {
    count <- min(block_rows, nrows - start + 1L)
    values <- terra::readValues(stack, row = start, nrows = count, mat = TRUE)
    valid <- complete.cases(values) & apply(values, 1L, function(row) all(is.finite(row)))
    if (!any(valid)) next
    row_index <- rep(start:(start + count - 1L), each = ncols)
    col_index <- rep(seq_len(ncols), times = count)
    cells <- terra::cellFromRowCol(template, row_index[valid], col_index[valid])
    coordinates <- terra::xyFromCell(template, cells)
    prediction <- predict_block(fit, epsg, method, coordinates[, 1], coordinates[, 2], values[valid, , drop = FALSE], predictors)
    if (length(prediction) != length(cells) || any(!is.finite(prediction))) stop("Non-finite or misaligned spatial prediction in block ", start)
    raw[cells] <- prediction
    kriged <- gstat::krige(residual ~ 1, locations = variogram$sp, newdata = sp::SpatialPointsDataFrame(cbind(coordinates[, 1], coordinates[, 2]), data.frame(row = seq_len(nrow(coordinates))), proj4string = sp::CRS(sf::st_crs(epsg)$wkt)), model = variogram$model$var_model, nmax = nrow(dataset$sites), debug.level = 0)
    residual[cells] <- kriged$var1.pred
    variance[cells] <- kriged$var1.var
  }
  raw <- terra::mask(raw, boundary)
  adjusted <- terra::mask(raw + residual, boundary)
  names(raw) <- "SOCS_pred"; names(adjusted) <- "SOCS_adjusted"; names(residual) <- "residual_kriged"; names(variance) <- "residual_variance"
  for (name in c("unadjusted", "adjusted", "kriging_residual", "kriging_variance")) {
    object <- switch(name, unadjusted = raw, adjusted = adjusted, kriging_residual = residual, kriging_variance = variance)
    terra::writeRaster(object, paste0(output_prefix, "_", name, ".tif"), overwrite = FALSE)
  }
  list(unadjusted = raw, adjusted = adjusted)
}

run_method <- function(dataset, method, output, block_rows, skip_raster = FALSE) {
  epsg <- dataset$meta$epsg[[1]]
  fit <- fit_sites(dataset$merged, epsg, method, dataset$predictors)
  variogram <- fit_variogram(fit$predictions$residual, dataset$merged, epsg)
  kriged_sites <- gstat::krige(residual ~ 1, locations = variogram$sp, newdata = sp::SpatialPointsDataFrame(cbind(dataset$merged$x, dataset$merged$y), data.frame(row = seq_len(nrow(dataset$merged))), proj4string = sp::CRS(sf::st_crs(epsg)$wkt)), model = variogram$model$var_model, nmax = nrow(dataset$merged), debug.level = 0)
  prediction <- fit$predictions
  prediction$kriged_residual <- as.numeric(kriged_sites$var1.pred)
  prediction$adjusted_prediction <- prediction$predicted + prediction$kriged_residual
  prediction$kriging_variance <- as.numeric(kriged_sites$var1.var)
  write.csv(prediction, file.path(output, paste0(method, "_predictions.csv")), row.names = FALSE)
  original <- metric_values(prediction$observed, prediction$predicted)
  adjusted <- metric_values(prediction$observed, prediction$adjusted_prediction)
  metrics <- data.frame(metric = c("RMSE", "MAE", "R2"), original = original[c("RMSE", "MAE", "R2")], adjusted = adjusted[c("RMSE", "MAE", "R2")], improvement_percent = 100 * (original[c("RMSE", "MAE", "R2")] - adjusted[c("RMSE", "MAE", "R2")]) / original[c("RMSE", "MAE", "R2")])
  metrics$method <- method
  write.csv(metrics, file.path(output, paste0(method, "_metrics.csv")), row.names = FALSE)
  summary <- list(method = method, basin = dataset$meta$basin, profile = Sys.getenv("SOCS_PROFILE"), raster_generated = !skip_raster, evaluation = "training_site_diagnostics_with_residual_interpolation_at_same_sites", not_independent = TRUE, bandwidth = as.numeric(fit$bandwidth), kernel = fit$kernel, original_metrics = as.list(original), adjusted_metrics = as.list(adjusted), n_candidates = NULL, fitting_sites = nrow(prediction), predictor_order = dataset$predictors, variogram_model = as.data.frame(variogram$model$var_model), residual_estimator = "automap::autofitVariogram + gstat::krige", predictions_at_samples = "same sites used to fit local regression and variogram", original_publication_training_note = "Historical R scripts evaluate residual kriging at modeled points; not comparable to Python 80/20 holdout.")
  writeLines(jsonlite::toJSON(summary, auto_unbox = TRUE, pretty = TRUE, digits = NA, na = "null"), file.path(output, paste0(method, "_summary.json")))
  if (!skip_raster) predict_raster(fit, variogram, epsg, method, dataset, file.path(output, method), block_rows)
}

environment_versions <- function() {
  packages <- c("sp", "spgwr", "GWmodel", "sf", "terra", "gstat", "automap", "jsonlite", "Rcpp")
  versions <- lapply(packages, function(p) if (requireNamespace(p, quietly = TRUE)) as.character(utils::packageVersion(p)) else NA_character_)
  names(versions) <- packages
  list(R = R.version.string, platform = R.version$platform, packages = versions)
}

main <- function(args = commandArgs(trailingOnly = TRUE)) {
  options_seen <- parse_cli(args)
  if (is.null(options_seen)) return(invisible(NULL))
  input <- normalizePath(options_seen$input, mustWork = FALSE)
  output <- normalizePath(options_seen$output, mustWork = FALSE)
  if (!dir.exists(input)) fail(paste("Input directory does not exist:", options_seen$input))
  if (dir.exists(output)) fail(paste("Output directory already exists:", output))
  Sys.setenv(SOCS_PROFILE = options_seen$profile)
  dataset <- read_contract(input)
  dir.create(dirname(output), recursive = TRUE, showWarnings = FALSE)
  scratch <- tempfile(paste0(".", basename(output), "-"), tmpdir = dirname(output))
  if (!dir.create(scratch)) fail("Unable to create isolated output directory")
  methods <- if (options_seen$method == "all") c("gwr", "gwrc") else options_seen$method
  success <- FALSE
  on.exit(if (!success && dir.exists(scratch)) unlink(scratch, recursive = TRUE), add = TRUE)
  for (method in methods) {
    cat("Fitting", options_seen$profile, dataset$meta$basin, method, "\n")
    fit_time <- system.time(run_method(dataset, method, scratch, options_seen$block_rows, options_seen$skip_raster))
    cat(method, "completed in", unname(fit_time[["elapsed"]]), "seconds\n")
  }
  manifest <- list(schema_version = 1L, profile = options_seen$profile, basin = dataset$meta$basin, methods = methods, block_rows = options_seen$block_rows, raster_generated = !options_seen$skip_raster, input_metadata_sha256 = unname(tools::md5sum(file.path(input, "metadata.json"))), environment = environment_versions())
  writeLines(jsonlite::toJSON(manifest, auto_unbox = TRUE, pretty = TRUE, na = "null"), file.path(scratch, "run_manifest.json"))
  if (!file.rename(scratch, output)) fail("Unable to commit completed output directory")
  success <- TRUE
  invisible(NULL)
}

tryCatch(main(), error = function(error) {
  message("Error: ", conditionMessage(error))
  quit(status = 1L, save = "no")
})
