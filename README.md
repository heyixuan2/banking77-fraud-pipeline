# Catching Fraud in the Chat Box

A continuously-updated intent-classification and fraud-review pipeline for
Banking77. DSAN 6000 (Big Data and Cloud Computing), Georgetown University,
Fall 2026.

**Team:** Yixuan He, Lanbin Fan, Zizheng Wang, Ken Qin

## Problem

Banking77 gives us 13,083 labelled customer-chat messages across 77 intents,
but a bank's real message stream is mostly *unreviewed*: `label = NA`. This
project builds an AWS prototype that ranks unreviewed messages for a fraud
reviewer's attention and folds completed reviews back into the next round of
intent training.

## Repository layout

| Path | Contents |
|---|---|
| `scripts/` | Log generator, EDA and query benchmarks (Polars, DuckDB, Athena) |
| `spark/` | PySpark intent classifier, fraud-risk scorer, scale-test log generator, run metrics |
| `final_report/` | Final report: Quarto Manuscript (HTML + PDF), published to GitHub Pages |
| `report/` | EDA and Spark progress reports (Quarto) |
| `progress/` | Progress report / technical discussion for the in-class check-in |
| `presentation/` | Final presentation slides (PDF and PPTX) and speaker notes |
| `figures/` | Benchmark and EDA outputs (JSON) |
| `requirements.txt` | Python dependencies |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate      # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Spark needs Java 8, 11 or 17. The AWS CLI (used by `scripts/athena_setup.sh`
and `scripts/bench.py`) and Quarto (to render `report/`) are installed
separately.

## The simulated log

Banking77's raw files are about 1 MB, so the production message log is
simulated: the 13,083 messages are replayed with light perturbation across
three branches (Washington DC, Addis Ababa, Yuzhno-Sakhalinsk), each with its
own local business-hours traffic curve.

```bash
python scripts/generate_log.py --rows 50000000 --days 90 --out log
```

Output is Hive-partitioned Parquet, `date=YYYY-MM-DD/branch=<name>/`:

| Column | Type | Notes |
|---|---|---|
| `msg_id` | string | Stable ID, so a later review can be matched back |
| `label` | int32 | Intent code 0-76; **null** when not yet reviewed |
| `text` | string | Message body |
| `received` | timestamp | UTC |
| `injected_type` | string | Ground truth for evaluation only — null for ordinary rows |

About 5% of rows carry a label. `injected_type` marks the three patterns
planted for evaluation: `token_flooding` (messages over 999 characters),
`identity_fail_transfer` (identity-check failures followed by a transfer
request), and `drift_vocab` (a vocabulary shift on the
`supported_cards_and_currencies` intent that ramps in over the final third of
the window).

Data is never committed to this repository; see `.gitignore`.

## Progress

**EDA progress report (22 Nov)** — written in Quarto, rendered to both formats:

- `report/eda.qmd` — source
- `report/eda.pdf` — via Typst
- `report/eda.html` — self-contained

44,464,114 rows · 1.99 GB · 270 partitions · 90 days, at
`s3://dsan6000-banking77-team/raw/`. Quarto is also what the final report has
to be, so this doubles as the scaffolding for 13 December.

### Reproducing the data

The generator is deterministic, so every team member can produce a
byte-identical copy in their own AWS account rather than sharing a bucket
across accounts:

```bash
python scripts/generate_log.py --rows 50000000 --days 90 --start 2026-08-24 --out log
aws s3 sync log/ s3://<your-bucket>/raw/
```

### Scripts

| Script | What it does |
|---|---|
| `scripts/generate_log.py` | Builds the log from Banking77, writes partitioned Parquet |
| `scripts/eda.py` | First-pass profile from S3 with Polars |
| `scripts/eda2.py` | Hour-of-day, duplication, partition skew, vocabulary |
| `scripts/athena_setup.sh` | Creates the Glue/Athena external table over the log |
| `scripts/bench.py` | Times the same query on Polars, DuckDB and Athena |
| `scripts/make_figures.py` | Writes one PNG per figure into `report/figs/` |
| `scripts/probe.py` | Quick look at the log on S3: distinct texts, rows per partition, peak UTC hour per branch |
| `scripts/intents.csv` | Lookup from label code (0-76) to intent name |

Render the report with `quarto render report/eda.qmd`.

**Spark progress report (29 Nov)** — `report/spark.qmd`, rendered to
`report/spark.pdf` (2 pages) and `report/spark.html`.

The intent classifier is PySpark end to end, so the larger synthetic log can be
dropped in by changing `--log`:

```bash
# local test against a log on disk
spark-submit --master 'local[2]' --driver-memory 2g spark/intent_classifier.py \
  --log log/ --intents scripts/intents.csv --out out/ --metrics metrics.json

# the course's 1.17M-message file (orig_test rows held out as the test set)
spark-submit --master 'local[2]' --driver-memory 5g spark/intent_classifier.py \
  --expanded s3a://dsan6000-final/banking77/banking77_expanded.csv \
  --intents scripts/intents.csv --out out/ --metrics metrics.json

# the cluster, against S3
spark-submit --master spark://<master-private-ip>:7077 \
  --packages org.apache.hadoop:hadoop-aws:3.3.4 spark/intent_classifier.py \
  --log s3a://dsan6000-banking77-team/raw/ --intents scripts/intents.csv \
  --out s3a://dsan6000-banking77-team/model_v1/ --metrics metrics.json
```

| Script | What it does |
|---|---|
| `spark/intent_classifier.py` | Reads our log (`--log`) or the course file (`--expanded`); routes labeled/unlabeled rows, trains TF-IDF + multinomial logistic regression, scores unlabeled rows to `predictions/` (partitioned by date/branch), writes a weekly per-intent confidence table |
| `spark/make_test_log.py` | Spark generator for scale tests in the same schema; replays Banking77's **train split only**, so the official test split stays unseen |
| `spark/eval_official_test.py` | Scores saved models on the official 3,080-message test split |
| `spark/fraud_score.py` | Fraud-risk score (length + model uncertainty + risky intent) on `predictions/`; writes `review_queue/` and measures it against the planted attacks |
| `spark/metrics/` | Metrics JSON from the runs in the report |

Then rank the scored messages for review:

```bash
spark-submit --master 'local[2]' spark/fraud_score.py \
  --predictions out/predictions --out out/ --metrics fraud_metrics.json
```

On a 905,828-row log from our generator (517 planted attacks, 0.06% of
unreviewed messages), the combined score reaches ROC AUC 0.965, above each
signal alone (length 0.75, risky intent 0.84, uncertainty 0.47). Its top
1,000 messages hold all 261 token-flooding attacks but none of the 256
identity attacks, whose wording matches genuine verification questions; per
message, nothing separates them. Catching those needs customer-level history,
which the log does not have.

Settings that matter (see the report, §3): keep `--num-features` at 32768 or
below, and keep `--train-partitions` small (default 2 per core); the script
stores the trained coefficients as a dense matrix before scoring.

## Status (6 Dec)

| Deliverable | Status |
|---|---|
| Proposal, EDA report, Spark report, progress report | Done (`report/`, `progress/`) |
| Spark intent classifier, run on 13k / 906k / 2M / 10M / 1.17M rows | Done (`spark/metrics/`) |
| Fraud-risk score and review queue | Done (`spark/fraud_score.py`) |
| Final presentation slides and script | Done (`presentation/`) |
| Run on the EC2 Spark cluster (1 master + 4 workers) | **Not yet**: every run so far used Spark local mode on one 2-core machine |
| Dashboard over `review_queue/` and `drift_weekly/` | Not yet |
| Final report: Quarto manuscript on GitHub Pages (13 Dec) | Done: <https://heyixuan2.github.io/banking77-fraud-pipeline/> (source in `final_report/`; render with `cd final_report && quarto render`) |

