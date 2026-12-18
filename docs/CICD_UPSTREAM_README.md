# CI/CD Pipeline Failures Dataset

> **A comprehensive, multi-label benchmark dataset for automated CI/CD failure classification, root cause analysis, and self-healing research.**

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
[![Dataset Size](https://img.shields.io/badge/Main%20Dataset-7%2C777%20samples-blue)]()
[![OOD Set](https://img.shields.io/badge/OOD%20Validation-489%20samples-orange)]()
[![Columns](https://img.shields.io/badge/Features-28%20columns-green)]()

---

## Overview

This dataset was collected and curated as part of a research project on **self-healing CI/CD pipelines** using machine learning. It contains richly annotated CI/CD error logs spanning 9 pipeline components, 13+ failure categories, and 4 severity levels — along with ground-truth fix commands, verification steps, and automation metadata.

The dataset is designed to support:
- **Multi-label failure classification** (component, category, severity, root cause group, pipeline stage)
- **Fix recommendation** and automated remediation
- **Out-of-distribution (OOD) generalisation** evaluation via the included real-world validation set

---

## Files

| File | Rows | Description |
|------|------|-------------|
| `cicd_pipeline_failures_dataset.csv` | 7,777 | **Main dataset** — full annotated corpus used for training and evaluation |
| `cicd_real_ood_world_dataset.csv` | 489 | **OOD real-world validation set** — curated from live CI/CD logs, held out from training |
| `train.csv` | ~6,200 | Training split (80%) derived from the main dataset |
| `val.csv` | ~780 | Validation split (10%) derived from the main dataset |
| `test.csv` | ~780 | Test split (10%) derived from the main dataset |

---

## Dataset Schema (28 columns)

| Column | Type | Description |
|--------|------|-------------|
| `id` | string | Unique error identifier |
| `component` | categorical | Pipeline component (Docker, Jenkins, AWS, etc.) |
| `error_message` | text | Raw CI/CD log error message |
| `category` | categorical | High-level failure category (Network, Security, Database, etc.) |
| `root_cause` | text | Detailed root cause description |
| `root_cause_group` | categorical | Grouped root cause (Network, Container, Cloud, etc.) |
| `severity` | categorical | Severity level: `Low`, `Medium`, `High`, `Critical` |
| `solvable` | boolean | Whether the error is automatically resolvable |
| `fix_command` | text | Shell command(s) to remediate the error |
| `verification_command` | text | Command to verify the fix was successful |
| `expected_output` | text | Expected output after applying the fix |
| `rollback_required` | boolean | Whether a rollback is needed before the fix |
| `remediation_success` | boolean | Whether automated remediation succeeded |
| `solvability_score` | float | Confidence score for automated solvability (0–1) |
| `automation_level` | categorical | `Fully Automated`, `Semi-Automated`, `Manual` |
| `pipeline_stage` | categorical | Stage where failure occurred (Build, Deploy, Runtime, etc.) |
| `log_timestamp` | datetime | Timestamp of the failure log |
| `hour_of_day` | int | Hour of day (0–23) |
| `day_of_week` | categorical | Day of week |
| `business_hours` | categorical | `Yes` / `No` — whether failure occurred during business hours |
| `cloud_provider` | categorical | Cloud provider: `AWS`, `GCP`, `Azure`, `Unknown` |
| `cloud_region` | categorical | Cloud region (e.g., `us-west-2`, `eu-central-1`) |
| `os` | categorical | Operating system (e.g., `Ubuntu 22.04`, `Amazon Linux 2`) |
| `runtime` | categorical | Language runtime (e.g., `Python 3.11`, `Node.js 18`) |
| `framework` | categorical | Application framework (e.g., `Django`, `Rails`, `Spring`) |
| `pg_version` | categorical | PostgreSQL version where applicable |
| `fix_command_group` | categorical | Normalised fix strategy group for clustering |
| `split` | categorical | Dataset split label: `train`, `val`, `test` |

---

## Class Distribution (Main Dataset)

### By Component
| Component | Count |
|-----------|-------|
| Application | 1,415 |
| Docker | 1,157 |
| AWS | 1,117 |
| Network | 905 |
| Jenkins | 887 |
| PostgreSQL | 851 |
| Linux | 829 |
| GitHub Actions | 576 |
| Kubernetes | 40 |

### By Category
| Category | Count |
|----------|-------|
| Network | 765 |
| Database | 751 |
| Security | 710 |
| Container Runtime | 674 |
| CI Orchestration | 594 |
| Runtime | 575 |
| Authorization | 563 |
| Storage | 458 |
| Infrastructure | 450 |
| Configuration | 374 |

### By Severity
| Severity | Description |
|----------|-------------|
| Low | Non-blocking, informational issues |
| Medium | Degraded functionality, partial failures |
| High | Pipeline blocked, requires prompt attention |
| Critical | Full system/deployment outage |

---

## OOD Real-World Validation Set

The `cicd_real_ood_world_dataset.csv` file contains **489 curated real-world CI/CD failure logs** sourced from live pipeline environments across multiple organisations and cloud providers. This set was:

- **Never seen during training** — used exclusively for out-of-distribution (OOD) generalisation testing
- Annotated with the same 28-column schema as the main dataset
- Enriched with `source_url` links to the original log sources

This set is designed to stress-test model generalisation and measure the gap between in-distribution test performance and real-world deployment performance.

---

## Usage

```python
import pandas as pd

# Load main dataset
df = pd.read_csv("cicd_pipeline_failures_dataset.csv")

# Load OOD validation set
ood_df = pd.read_csv("cicd_real_ood_world_dataset.csv")

# Load pre-split train/val/test sets
train_df = pd.read_csv("train.csv")
val_df   = pd.read_csv("val.csv")
test_df  = pd.read_csv("test.csv")

print(f"Main dataset: {df.shape}")        # (7777, 28)
print(f"OOD test set: {ood_df.shape}")    # (489, 28)
print(f"Train: {train_df.shape}")
print(f"Val:   {val_df.shape}")
print(f"Test:  {test_df.shape}")
```

---

## Citation

If you use this dataset in your research, please cite:

```bibtex
@dataset{sendhav2026cicd,
  title     = {CI/CD Pipeline Failures Dataset: A Benchmark for Self-Healing Pipeline Research},
  author    = {Sendhav, Riaan},
  year      = {2026},
  publisher = {GitHub},
  url       = {https://github.com/riaansendhav-cmd/cicd-selfhealing-dataset}
}
```

---

## License

This dataset is released under the [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) license.
You are free to share and adapt the data for any purpose, provided appropriate credit is given.

---

## Contact

For questions or collaboration, please open a [GitHub Issue](https://github.com/riaansendhav-cmd/cicd-selfhealing-dataset/issues).
