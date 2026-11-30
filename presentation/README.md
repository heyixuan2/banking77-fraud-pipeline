# Final presentation

Catching Fraud in the Chat Box: a Spark pipeline that keeps a bank's chatbot
intent model up to date and ranks messages for fraud review.

| File | Contents |
|---|---|
| [`final_presentation_slides.pdf`](final_presentation_slides.pdf) | The 13 slides (12 presented + a backup glossary) |
| [`speaker_notes.md`](speaker_notes.md) | The script for every slide, with who speaks and for how long |

## Who presents what (about 12 minutes)

| Slides | Speaker | Topic |
|---|---|---|
| 1–3 | Ken Qin | Introduction, the problem, the architecture |
| 4–6 | Yixuan He | The simulated log, EDA findings, query engines |
| 7, 10, 11 | Zizheng Wang | The Spark pipeline, accuracy on real vs synthetic text, fraud signals |
| 8, 9, 12 | Lanbin Fan | Wrestling with Spark, scaling, lessons and next steps |
| 13 | (backup) | Glossary of terms, shown only if asked |

All numbers come from the runs in `spark/metrics/` and the EDA report. Every
Spark run so far was on one 2-core machine; slide 9 should be updated once the
EC2 cluster runs are done.
