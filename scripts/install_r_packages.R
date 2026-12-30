# Install the two spatial packages absent from conda-forge, using pinned sources.
package_versions <- c(spgwr = "0.6.37", GWmodel = "2.4.1")  # normalized packageVersion output
package_filenames <- c(spgwr = "spgwr_0.6-37.tar.gz", GWmodel = "GWmodel_2.4-1.tar.gz")
for (package in names(package_versions)) {
  if (requireNamespace(package, quietly = TRUE) && as.character(packageVersion(package)) == package_versions[[package]]) {
    message(package, " ", package_versions[[package]], " already installed")
    next
  }
  filename <- sprintf("%s_%s.tar.gz", package, package_versions[[package]])
  urls <- c(
    sprintf("https://cloud.r-project.org/src/contrib/%s", filename),
    sprintf("https://cloud.r-project.org/src/contrib/Archive/%s/%s", package, filename)
  )
  destination <- file.path(tempdir(), filename)
  downloaded <- FALSE
  for (url in urls) {
    status <- tryCatch(download.file(url, destination, mode = "wb", quiet = TRUE), error = function(e) 1L)
    if (identical(as.integer(status), 0L) && file.exists(destination)) { downloaded <- TRUE; break }
  }
  if (!downloaded) stop("Could not download pinned package source: ", filename)
  install.packages(destination, repos = NULL, type = "source", lib = .libPaths()[[1L]])
  if (as.character(packageVersion(package)) != package_versions[[package]]) stop("Version mismatch after installing ", package)
}
