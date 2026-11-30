# Banking77 Fraud Pipeline: Progress Report / Technical Discussion

Yixuan He, Lanbin Fan, Zizheng Wang, Ken Qin · DSAN 6000 · updated Dec 1, 2026 · [Repo](https://github.com/heyixuan2/banking77-fraud-pipeline) · [Spark report](https://github.com/heyixuan2/banking77-fraud-pipeline/blob/main/report/spark.pdf)

PDF copy: [`progress_report_technical_discussion.pdf`](progress_report_technical_discussion.pdf)

## Our progress, in your template

> Since our group found during EDA that **95% of messages are never reviewed** and that **vocabulary drift on one intent is invisible in the overall numbers**, we were interested in **training an intent classifier on the reviewed messages and scoring every unreviewed message** with Spark, so that it scales to the course’s 1.17M-message file and our 44.5M-row log. We developed and tested our approach on the 13,083 original messages and on 2M- and 10M-row samples of our log, then ran it on the **full 1.17M-message course file** with Spark MLlib, **so far in local mode on one machine (2 cores, 5 GB of memory), not yet on a cluster with worker nodes**. It took **33 minutes** in total, after several failed attempts along the way (three out-of-memory crashes and a 23× scoring slowdown). We had **1,172,594 messages trained into a 77-intent model** and, on the 10M-row log, **9,499,340 unreviewed messages scored** with an intent and a confidence, ready to be analyzed for the final presentation next week.

## Filling in the blanks

| Blank in the template | Our answer | Where it comes from |
| --- | --- | --- |
| What we found in EDA | 95% of the 44.5M rows have no label; only 492,380 distinct texts; drift on intent 54 rose from 0% to 69% of reviewed messages in five weeks but barely moves overall accuracy | EDA report (22 Nov) |
| Data-processing step | TF-IDF features (words and word pairs) → multinomial logistic regression over 77 intents → score every unreviewed message → weekly per-intent confidence table | `spark/intent_classifier.py` |
| Why Spark | Training on the 1.17M-message course file needs more than 2 GB of memory; the same code runs unchanged on the 44.5M-row log | Spark report §3 |
| Sample we tested on | 13,083 original messages; 2M- and 10M-row samples of our log; a 905,828-row log from our generator | `spark/metrics/` |
| Full run | `s3a://dsan6000-final/banking77/banking77_expanded.csv`, 1,175,670 messages, official test messages held out | `course_expanded_1.17M.json` |
| Worker nodes | **Not yet.** Local mode, 2 cores. Planned: EC2 cluster, 1 master + 4 workers | — |
| Run time | 33 min total, 32 min of it training (course file); 16 min for the 10M-row log | metrics JSON |
| Failed attempts | Out of memory on the 13k-row original (40M weights); out of memory at 2M rows (200 partitions); scoring 23× too slow (weights stored as a sparse matrix); out of memory on the course file with 2 GB | Spark report §3 |
| Result rows | 1,172,594 training messages → model; 3,076 official test messages scored; 9,499,340 unreviewed messages scored on the 10M-row log | metrics JSON |

## What we’ll present: the surprise

| Trained on | Training texts | Accuracy on Banking77’s official test messages |
| --- | --- | --- |
| Original Banking77 training split | 10,003 | 83.8% |
| Our replayed log, 10M rows | 189,739 | 83.3% |
| Course expanded file (official test rows held out) | 1,172,594 | 70.7% |

More synthetic text made the model worse on real messages. The synthetic messages are 3–5× longer than real ones (median 158–226 characters vs 45) and share filler such as “Any advice?” across every intent, so the model learns the style rather than the intent.

## Our questions for you

1. **Synthetic vs real text:** should we study this gap as a finding, or work around it (weight the original messages more, strip the filler)? And should the official test messages stay our only test set?
2. **Spark version and cluster:** our second model uses Spark NLP, which needs Spark 4.1.2 (our runs used 3.5.3). Can we run the project on the HW8 cluster setup?
3. **Fraud labels:** there are no real fraud labels, so we evaluate on attack patterns we planted ourselves. Is that acceptable for the final report?
