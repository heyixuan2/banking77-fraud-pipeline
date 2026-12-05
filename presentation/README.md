# Final presentation

Catching Fraud in the Chat Box: a Spark pipeline that keeps a bank's chatbot
intent model up to date and ranks messages for fraud review.

| File | Contents |
|---|---|
| [`final_presentation_slides.pdf`](final_presentation_slides.pdf) | 12 slides: 11 presented + a backup glossary |
| [`speaker_notes.md`](speaker_notes.md) | The script for every slide, with who speaks and for how long |

## Who presents what (about 10 minutes)

| Slides | Speaker | Topic | Time |
|---|---|---|---|
| 1–3 | Ken Qin | Introduction, the problem, the architecture | ~2 min 20 s |
| 4–5 | Yixuan He | The simulated log, EDA findings | ~2 min |
| 6–8 | Zizheng Wang | The Spark pipeline, accuracy on real vs synthetic text, the fraud-risk score | ~3 min |
| 9–11 | Lanbin Fan | Wrestling with Spark, scaling, lessons and next steps | ~2 min 30 s |
| 12 | (backup) | Glossary of terms, shown only if asked | — |

All numbers come from `spark/metrics/` and the EDA report. Every Spark run so
far used Spark local mode on one 2-core machine; slide 10 should be updated
once the EC2 cluster runs are done.
