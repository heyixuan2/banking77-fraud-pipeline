# Banking77 Fraud Pipeline: Progress Brief

Yixuan He, Lanbin Fan, Zizheng Wang, Ken Qin · DSAN 6000 · Nov 30, 2026 · [Repo](https://github.com/heyixuan2/banking77-fraud-pipeline) · [Spark report](https://github.com/heyixuan2/banking77-fraud-pipeline/blob/main/report/spark.pdf)

PDF copy: [`progress_brief_2026-11-30.pdf`](progress_brief_2026-11-30.pdf)

**Our intent classifier runs end to end in PySpark, but training on your new 1.17M-message file lowered accuracy on real messages from 83.8% to 70.7%.** We want your steer on that before the final two weeks.

## Where we are

- **One Spark script, four inputs, no code changes:** original Banking77, our 44.5M-row simulated log, 2M- and 10M-row test logs, and `s3a://dsan6000-final/banking77/banking77_expanded.csv`. Each takes a one-path change.
- **Pipeline:** TF-IDF (unigrams + bigrams) → multinomial logistic regression over 77 intents → scores unreviewed messages to Parquet, partitioned by date and branch → weekly per-intent confidence table for drift.
- **Scaling:** 5× more rows took 2.1× as long. Out-of-memory problems came from model width and partition count, not row count. The 1.17M-message file is the first input that needed more than 2 GB of memory.
- **Not yet done:** every run so far is on one 2-core machine, not the EC2 cluster.

## The surprise

| Trained on | Training texts | Accuracy on Banking77 official test (3,076–3,080 msgs) |
| --- | --- | --- |
| Original Banking77 training split | 10,003 | 83.8% |
| Our replayed log, 10M rows | 189,739 | 83.3% |
| Your expanded file (official test rows held out) | 1,172,594 | 70.7% |

The synthetic messages are 3–5× longer than real ones (median 158–226 characters vs 45). They also share filler across every intent ("Any advice?", "Is this something support can help with?"). A bag-of-words model learns that style, and real messages don't have it.

## Our questions for you

1. **Synthetic vs real text:** should we study this gap as a finding, or work around it (weight the original messages more, strip the filler)? And should the official test messages stay our only test set?
2. **Spark version:** our second model uses Spark NLP, which you said needs Spark 4.1.2 (our runs used 3.5.3). Can we run the project on the HW8 cluster setup?
3. **Fraud labels:** there are no real fraud labels, so we evaluate on attack patterns we planted ourselves. Is that acceptable for the final report?
