# Native R setup for the portable workflow. Run through scripts/workflow.py
# to install into the repository-local .Rlibrary. The Linux reference lock
# remains environment/r-environment.yml; native package versions may differ.
if (getRversion() < "4.4.3") stop("R >= 4.4.3 is required")
pkgs <- c("sp", "spgwr", "GWmodel", "sf", "terra", "gstat", "automap", "jsonlite")
local_lib <- Sys.getenv("R_LIBS_USER")
if (!nzchar(local_lib) || !dir.exists(local_lib)) stop("Use python scripts/workflow.py setup-r")
.libPaths(c(local_lib, .libPaths()))
repo <- Sys.getenv("RSPM")
if (!nzchar(repo)) repo <- "https://cloud.r-project.org"
options(repos = c(CRAN = repo))
if (Sys.info()[["sysname"]] %in% c("Windows", "Darwin")) {
  options(install.packages.compile.from.source = "never")
}
missing <- pkgs[!vapply(pkgs, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) install.packages(missing, lib = local_lib, dependencies = NA)
missing <- pkgs[!vapply(pkgs, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) stop("Could not load required R packages: ", paste(missing, collapse = ", "))
versions <- data.frame(Package = pkgs, Version = vapply(pkgs, function(p) as.character(packageVersion(p)), character(1)))
write.csv(versions, file.path(local_lib, "native-package-versions.csv"), row.names = FALSE)
writeLines(capture.output(sessionInfo()), file.path(local_lib, "native-sessionInfo.txt"))
print(versions, row.names = FALSE)
cat("R spatial imports OK\n")
