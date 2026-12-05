# Final presentation: speaker script

Catching Fraud in the Chat Box · DSAN 6000 · Yixuan He, Lanbin Fan, Zizheng Wang, Ken Qin

Slides: [`final_presentation_slides.pdf`](final_presentation_slides.pdf). Target length: about 10 minutes. Slide 12 is a backup glossary.

## Slide 1: Catching Fraud in the Chat Box

[Speaker: Ken Qin, about 20 seconds]

Hi everyone, we’re Yixuan, Lanbin, Zizheng and I’m Ken. Our project is “Catching Fraud in the Chat Box”: a Spark pipeline that keeps a bank chatbot’s intent model up to date and ranks messages for a fraud reviewer. I’ll cover the problem and architecture, Yixuan the data, Zizheng the model and results, and Lanbin the Spark engineering and next steps.

## Slide 2: A bank’s chatbot stream is huge, constant and almost entirely unreviewed

[Speaker: Ken Qin, about 45 seconds]

We used Banking77: 13,083 real customer messages to a bank’s chatbot, each labelled with one of 77 intents, like “card arrival” or “request refund.” It’s clean but tiny, about one megabyte.

A real chatbot stream is the opposite: huge, constant, and almost entirely unlabelled. Only about 5% of messages ever get reviewed by a person. The bank wants to raise its fraud detection rate, meaning catch people using the chatbot to get around checks a human agent would make. So we need two things: keep an intent model up to date from the few reviewed messages, and rank the other 95% so a reviewer sees the riskiest ones first.

## Slide 3: From the chatbot’s database to a fraud review queue

[Speaker: Ken Qin, about 1 minute 15 seconds]

Here’s the pipeline in five stages. One: the chatbot’s live database, one row per message, with the label empty until someone reviews it. Two: we never run analytics on that database; we copy it out in micro-batch snapshots, scheduled per branch, because our three branches are busiest at 6 p.m., 10 a.m. and 2 a.m. UTC. Three: the snapshots land in an S3 data lake as Parquet, one folder per date and branch. We chose a lake because the text is messy and keeps changing. Four, in blue: Spark trains the intent model on reviewed messages and scores every unreviewed one. Five: the scores feed a review queue ranked by fraud risk, plus weekly drift alerts. And the orange loop: reviewer decisions become labels for the next training run. Yixuan will show the data.

## Slide 4: We replayed Banking77 into a 44.5-million-row production log

[Speaker: Yixuan He, about 55 seconds]

Thanks, Ken. Since Banking77 is only a megabyte, we built a simulated production log. Our generator replays the messages with small changes across three branches, Washington DC, Addis Ababa and Yuzhno-Sakhalinsk, with timestamps that follow each branch’s business hours.

The result is 44.5 million messages over 90 days: about 2 gigabytes of Parquet on S3 in 270 partitions, one per date and branch. Like a real stream, only 5% carry a label. One extra column, injected_type, marks patterns we planted so we can measure against them: very long “token flooding” messages, identity-check failures followed by transfer requests, and a vocabulary drift on one intent.

## Slide 5: Two EDA findings that changed our design

[Speaker: Yixuan He, about 1 minute]

Two EDA findings changed our design. On the left, messages by hour in each branch’s local time: all three peak around 1 p.m., but in UTC that’s 6 p.m., 10 a.m. and 2 a.m. There’s no common quiet hour, so snapshots are scheduled per branch.

On the right is the drift we planted, based on the vignette’s Zimbabwe-gold example. On one intent, the new wording goes from 0% to 69% of reviewed messages in five weeks. But one intent out of 77 barely moves overall accuracy, so a single global metric would miss it. That’s why our pipeline tracks confidence per intent, per week. Zizheng will take it from here.

## Slide 6: One PySpark script handles every input

[Speaker: Zizheng Wang, about 55 seconds]

Thanks, Yixuan. The modelling is one PySpark script. It reads either our log or the course’s 1.17-million-message file; routes reviewed messages to training and the rest to scoring; turns text into TF-IDF features from single words and word pairs, which in plain words means counting words but weighting rare, telling ones more; trains a multinomial logistic regression over the 77 intents with MLlib; and writes every message’s intent and confidence back to Parquet. Switching datasets means changing one path in the command at the bottom. So what did the model learn?

## Slide 7: More synthetic text made the model worse on real messages

[Speaker: Zizheng Wang, about 1 minute]

All three numbers are accuracy on Banking77’s official test messages, which no model trained on. Trained on the 10,003 original messages: 83.8%. Trained on our 10-million-row replayed log: 83.3%, because replaying the same sentences adds rows but no new information.

Then the course released 1.17 million new, all-different messages. We expected a boost. Instead, accuracy on real messages fell to 70.7%. The reason: the synthetic messages are three to five times longer than real ones and share polite filler like “Any advice?” across every intent. A word-based model learns that style, and real customers don’t write that way. The bottleneck isn’t Spark or data volume; it’s whether synthetic text looks real.

## Slide 8: The risk score catches flooding, not identity attacks

[Speaker: Zizheng Wang, about 1 minute]

Then we turned intent into fraud. Our risk score adds three signals: message length, the model’s uncertainty, and whether the predicted intent is about identity checks, security or moving money. We scored 860,000 unreviewed messages, of which 517, about 0.06%, were planted attacks.

Combined, the score separates attacks from normal messages well: a ROC AUC of 0.965, above any single signal. In a 1,000-message review queue it catches every one of the 261 flooding attacks. But it catches none of the 256 identity attacks, because “my verification failed” looks exactly like a genuine customer question. To catch those you need each customer’s message history, which our data doesn’t have. Lanbin will cover what it took to run all this in Spark.

## Slide 9: Memory followed model size, not row count

[Speaker: Lanbin Fan, about 1 minute]

Thanks, Zizheng. We ran Spark with only 2 gigabytes of memory on purpose, so problems would show up cheaply, and they did. The lesson: memory followed the size of the model and how the data was split, not the number of rows.

It crashed on just 13,000 messages because the model had 40 million weights; we shrank the feature space. It crashed again at 2 million rows because the data sat in 200 partitions, each sending a full update every training step; two partitions per core fixed it and cut each step from 36 seconds to about 2. Scoring was 23 times too slow until we stored the weights densely. And the course’s 1.17-million-message file was the first input that genuinely needed more memory: it ran with 5 gigabytes in 33 minutes.

## Slide 10: Five times more rows took about twice as long

[Speaker: Lanbin Fan, about 45 seconds]

Here’s how the same script scaled, with no code changes. The original 13,000 messages took under 3 minutes; 2 million rows took about 7; 10 million rows about 16. So five times more rows took about twice as long. Scoring, in blue, grows with the rows and ran at 22,000 to 25,000 messages a second on two cores. Training grows much more slowly because it only sees distinct reviewed messages. To be clear, all of this ran in Spark’s local mode on one two-core machine, not yet on our EC2 cluster.

## Slide 11: What we learned, and what comes next

[Speaker: Lanbin Fan, about 45 seconds]

Three lessons. Write Spark even for small data: every bigger dataset dropped in by changing a path. In Spark, memory follows model size and partitions, not row count. And synthetic text has to look like real text, or more of it hurts.

Next, we’ll run the same jobs on our EC2 cluster with one, two and four workers on the full log and the course file; close the synthetic gap by weighting real messages and stripping filler; and add customer-level history and Spark NLP embeddings to catch the identity attacks. The code and reports are in our GitHub repo. Thank you, we’re happy to take questions.

## Slide 12: Glossary: the terms in plain words

[Backup slide: not part of the 12-minute talk]

Keep this slide after the closing slide. If someone in the audience asks what a term means, such as OLTP, Parquet, a shuffle or TF-IDF, jump here and read the one-line definition.
