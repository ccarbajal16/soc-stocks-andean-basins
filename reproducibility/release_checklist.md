# Release checklist

- [ ] Author chooses separate licenses for code and data compatible with the article and institutional policy.
- [ ] Author confirms permission to publish coordinates, sampled locality fields and supplied covariate layers.
- [ ] Author documents which historical results, if any, are included as reference outputs rather than newly reproduced runs.
- [ ] Full runs or explicitly scoped verified runs are recorded and the README does not overstate partial execution.
- [ ] `make test` passes on the exact commit to release.
- [ ] `make release` produces code and data archives on a clean commit and both hashes are retained.
- [ ] Author creates the GitHub repository, Zenodo deposit and reserved DOI; none are created by this local implementation.
- [ ] Replace DOI placeholders in .zenodo.json/CITATION.cff after the real DOI exists; never invent one.
