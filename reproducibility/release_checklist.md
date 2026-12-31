# Release checklist — software v1.0.1

- [x] Keep the existing MIT license and software v1.0.0 Zenodo DOI as historical references.
- [x] Continue using the versioned, unchanged v1.0.0 data archive (10.5281/zenodo.25803315).
- [ ] Verify Python and R synthetic tests in the four native runner environments (Linux x64, Windows x64, macOS Apple Silicon and Intel).
- [ ] Run the real-data checks with the archived input; record any unavailable paths, numerical differences or skipped tests.
- [ ] Document exactly which runs passed; do not claim real-scale raster completion without actual execution.
- [ ] Build the code-only archive on the exact clean release commit and record its SHA-256.
- [ ] Publish a new GitHub software release only after review. Zenodo should archive it as a new version; use its assigned software DOI in the citation metadata, not the old v1.0.0 DOI.
