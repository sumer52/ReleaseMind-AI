# Dataset report

| Corpus | Rows | Role |
|---|---:|---|
| CI/CD failure main — upstream training split | 5,443 | Reviewed candidates only |
| Main validation | 1,167 | Held out |
| Main test | 1,167 | Held out |
| External OOD set | 489 | Held out |
| GitHub Actions research reference | 375 | Taxonomy only, separate |
| Total source records | 8,641 | No derived duplicate counting |

Main and external datasets are original downloaded source content or split derivatives. Upstream dataset declared CC BY 4.0. Research reference has no explicit license found: do not redistribute publicly; it is excluded by `.gitignore`. Source details: `DATASET_SOURCE_NOTES.md` and `CICD_UPSTREAM_README.md`. Original full source archive is available in the separate dataset ZIP; this project includes the split files rather than duplicate raw corpus.

The earlier dataset preparation parsed exact counts and checked unique IDs / exact normalized component+error message signatures across upstream splits: no overlap detected between train versus validation, test or external OOD. Near duplicates, source provenance and label truth were not independently audited. Main data is primarily failure cases, with post-failure labels, therefore inappropriate for directly measuring prospective deployment risk accuracy. `Engine.import_candidates` only reads the training CSV, samples across components, uses stable content-derived scoped IDs, labels all examples `source_reported`, and requires explicit confirmation. Evaluation files never enter memory retention.

Controlled lab does not derive labels from Kaggle or this corpus; actual subprocess exit codes determine ground truth. Real workflow pass and fail outcomes must be collected from the authorized test repository for a more representative prospective study. Source fix commands are untrusted descriptions, not executable instructions.

`DATASET_INVENTORY.csv` records the included files and their checksums. `UPSTREAM_INVENTORY.csv` refers to the original separate dataset package, not the paths in this project.
