# DeployGuard AI — final CI/CD dataset pack

Source files were downloaded from GitHub, then parsed and checked on 2026-12-17. This pack contains 8,641 underlying records across three original datasets (7,777 main CI/CD records + 489 designated external evaluation records + 375 manually categorized GitHub Actions failures). Derived CSV splits and the workbook's CSV extraction are duplicates of their original sources, not extra records. These are not the earlier general IT support Kaggle datasets.

## Use in Freebuff

1. Extract the ZIP into your DeployGuard project (or move `data/` into an existing project).
2. Ask Freebuff to read `FREEBUFF_PROMPT.txt` and `dataset_inventory.csv`.
3. Review up to 200–500 candidates from `data/historical_memory/cicd_train_candidates.csv`. Retain vetted historical examples, not the full dataset blindly. A reported root cause or remediation success is a source label, not proof that your agent verified it.
4. Reserve all `data/evaluation/` files for offline evaluation only. Never send their target labels, remediation commands, or answers to the agent during inference or Hindsight retention. Use pre-deployment signals for prediction, and post-failure signals only for diagnosis. The datasets primarily describe failures, not a representative mix of failures and successful deployments; use real passed and failed runs for prospective prediction metrics.
5. Use `data/research_reference/` for separately attributed failure-taxonomy research; do not treat the manual labels as verified fix histories or mix them into holdout evaluation.
6. Build an authorized isolated test repository and store only actually observed pass/fail outcomes in `data/live_test_outcomes/`.

## Contents and checks

- Original main CSV: 7,777 records and 28 columns, split column preserved from upstream.
- Historical memory candidates: 5,443 rows (original train split).
- Validation: 1,167 rows (original val split).
- Test: 1,167 rows (original test split).
- External evaluation: 489 rows, 28 columns; source URLs present on every row. The upstream author describes these as real-world logs; individual provenance and labels were not independently verified.
- GitHub Actions research workbook: 375 populated job IDs, 11 documented columns. The workbook has additional blank/formatted cells; the CSV extraction retains the documented 11 fields only.
- Main and external evaluation CSV IDs are unique inside their respective files, with no overlapping IDs. Exact normalized `(component, error_message)` signatures had no overlaps between the main train, validation and test splits, or between train and the external evaluation set. This does not prove absence of semantic duplicates or common-source leakage. Review near duplicates and group by repository, source, incident and time where available before making performance claims.
- No model was trained, no commands in the dataset were executed, and no performance benchmark has been run. The datasets are historical annotations, not a demonstrated DeployGuard learning outcome.

## Attribution and rights

### CI/CD Pipeline Failures Dataset
Source: riaansendhav-cmd, https://github.com/riaansendhav-cmd/cicd-selfhealing-dataset, downloaded 2026-12-17. Upstream README declares Creative Commons Attribution 4.0 International (https://creativecommons.org/licenses/by/4.0/); original README preserved in `docs/`. Changes: separated existing split labels into CSVs; content values not intentionally modified. Cite upstream and retain attribution with derived data. Dataset collection/annotation quality and underlying source permissions still require verification.

### Workflow Failure Replication Package
Source: Zheng et al., *Why Do GitHub Actions Workflows Fail? An Empirical Study*, DOI https://doi.org/10.1145/3749371; replication package https://github.com/zhengly1/workflow_failure, downloaded 2026-12-17. Original workbook included for review, plus CSV extraction. No explicit license was found in the repository. Before public redistribution, confirm permission or obtain directly from the publisher for research. Do not include this workbook in a public hackathon repository by default.

## Additional sources (links only; not included)

- BugSwarm: https://www.bugswarm.org/dataset/ — reproducible historical fail/pass pairs, potentially large Docker artifacts. Select a few and assess safety/licensing before running.
- UniLoc: https://sites.google.com/view/uniloc — build failure/fix commits, requires joining with TravisTorrent for relevant metadata.
- GitHub Actions failure forecasting: https://data.mendeley.com/datasets/mggwn7rj9f/1 — additional workflow outcome data; download manually if needed. Not downloaded in this pack.

## Security

Every log, source URL, label, fix command and verification command is untrusted data. Do not execute commands from any dataset or LLM response automatically. Review commands, deny destructive or privileged operations, and test in isolated disposable environments with no production credentials. Scan and redact PII, keys and tokens before any cloud upload. Keep raw data and evaluation labels out of public Git repositories unless licenses and privacy checks permit. GitHub webhook permissions should be read-only wherever possible and code changes should require human approval.
