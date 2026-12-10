# Final presentation: speaker notes

Catching Fraud in the Chat Box · DSAN 6000 · Yixuan He, Lanbin Fan, Zizheng Wang, Ken Qin

Slides: [`final_presentation_slides.pdf`](final_presentation_slides.pdf). 12 slides, about 10 minutes.

Each slide has two paragraphs. **Say** is what the presenter tells the audience. **Why** explains why it is said that way, tied to the course guidance, and names the repo file behind each number so the presenter can answer questions instead of reading.

The course publishes no grading rubric for presentations; the “Why” notes cite what it does publish: the final-project page (conference-talk framing, industry vs academic track, time limits), the Banking77 vignette, the professor’s technical-discussion template and Spark-report guidance, and the midterm pipeline structure.

## Slide 1: Catching Fraud in the Chat Box

*Presenter · about 20 seconds*

**Say:** We’re Yixuan, Lanbin, Zizheng and Ken, and our project is “Catching Fraud in the Chat Box”: a Spark pipeline that keeps a bank chatbot’s intent model up to date and ranks messages for a fraud reviewer. In the next ten minutes we’ll go from the problem, through our data and Spark pipeline, to what we found.

**Why:** The course frames final presentations like a conference talk with a strict, group-size-based time limit, so we state the route in one sentence and keep to it. Calling it a pipeline that ranks messages for a reviewer places us in the course’s “industry track”: a proof-of-concept is the core of the talk. Everything in this deck is in the repo, starting from README.md.

## Slide 2: Most chatbot messages are never reviewed

*Presenter · about 45 seconds*

**Say:** We used Banking77: 13,083 real customer messages to a bank’s chatbot, each labelled with one of 77 intents, like “card arrival” or “request refund.” It’s clean but tiny, about one megabyte. A real chatbot stream is the opposite: huge, constant, and almost entirely unlabelled; in our simulation only about 5% of messages ever get reviewed. The bank wants to raise its fraud detection rate, so we need to keep an intent model up to date from the few reviewed messages and rank the other 95% for a reviewer. The four cards at the bottom are real Banking77 intents; the last three are the kind a fraudster would use.

**Why:** We open with the bank’s goal from the course’s Banking77 vignette, not with the dataset, because the vignette defines success as a higher fraud detection rate; every later slide answers that goal. The 13,083 messages and 77 intents come from the Banking77 dataset; the 5% review rate is the labelled fraction set in scripts/generate_log.py and measured in report/eda.pdf, so if asked “why 5%?”, point there.

## Slide 3: From the chatbot’s database to a fraud review queue

*Presenter · about 1 minute 10 seconds*

**Say:** Here’s the pipeline in five stages. One: the chatbot’s live database, one row per message, with the label empty until someone reviews it. Two: we never run analytics on that database; we copy it out in micro-batch snapshots, scheduled per branch, because our three branches are busiest at 6 p.m., 10 a.m. and 2 a.m. UTC. Three: the snapshots land in an S3 data lake as Parquet, one folder per date and branch, chosen because the text is messy and keeps changing. Four: Spark trains the intent model on reviewed messages and scores every unreviewed one. Five: the scores feed a review queue ranked by fraud risk, plus weekly drift alerts, and reviewer decisions flow back as new labels.

**Why:** The five stages follow the course’s own pipeline structure from the midterm vignettes: OLTP, ingest, OLAP storage, querying and scaling, then serving. That lets the audience map each box to a lecture topic. The snapshot timing comes from the hour-of-day chart in report/eda.pdf; the 270 folders and 1.99 GB are in README.md under “The simulated log”.

## Slide 4: We replayed Banking77 into a 44.5-million-row production log

*Presenter · about 50 seconds*

**Say:** Since Banking77 is only a megabyte, we built a simulated production log. Our generator replays the messages with small changes across three branches, Washington DC, Addis Ababa and Yuzhno-Sakhalinsk, with timestamps that follow each branch’s business hours. The result is 44.5 million messages over 90 days: about 2 gigabytes of Parquet on S3 in 270 partitions. Like a real stream, only 5% carry a label. One extra column, injected_type, marks patterns we planted so we can measure against them: very long token-flooding messages, identity-check failures followed by transfer requests, and a vocabulary drift on one intent. In the 906,000-row sample we scored, that column marks 261 flooding messages, 256 identity-then-transfer attacks and 1,394 drifted messages.

**Why:** The course asks every project to show its data’s scale and feasibility, and the professor noted that some course datasets turned out small enough to fit in RAM; this slide shows how we reached 44.5 million rows. Naming the planted patterns now sets up the fraud results later, because they are our only ground truth. Row count, size and partitions are in README.md and report/eda.pdf; the generator, which is deterministic, is scripts/generate_log.py.

## Slide 5: Two EDA findings that changed our design

*Presenter · about 55 seconds*

**Say:** Two EDA findings changed our design. On the left, messages by hour in each branch’s local time: all three peak around 1 p.m., but in UTC that’s 6 p.m., 10 a.m. and 2 a.m., so there is no common quiet hour and snapshots are scheduled per branch. On the right is the drift we planted, based on the vignette’s Zimbabwe-gold example: on one intent the new wording goes from 0% to 69% of reviewed messages in five weeks. One intent out of 77 barely moves overall accuracy, so a single global metric would miss it, and that’s why our pipeline tracks confidence per intent, per week.

**Why:** The professor’s technical-discussion template begins “Since our group found ___ during our EDA, we were interested in doing ___ with Spark”. This slide fills that first blank, and each finding is tied to a design decision rather than shown for its own sake. Both charts are in report/eda.pdf, generated by scripts/make_figures.py; the 69% figure is in the drift section of the same report.

## Slide 6: One PySpark script handles every input

*Presenter · about 50 seconds*

**Say:** The modelling is one PySpark script. It reads either our log or the course’s 1.17-million-message file; routes reviewed messages to training and the rest to scoring; turns text into TF-IDF features from single words and word pairs, which means counting words but weighting rare, telling ones more; trains a multinomial logistic regression over the 77 intents with MLlib; and writes every message’s intent and confidence back to Parquet. Switching datasets means changing one path in the command at the bottom. We ran it in Spark local mode on one machine; on the EC2 cluster only the master address changes. Because the log replays the same sentences, we remove duplicate texts before splitting, so no sentence is in both training and test.

**Why:** The professor asked that projects with smaller-than-expected data confirm their code is written in Spark, so larger synthetic data can be “dropped in” when ready. Showing the one command with a path argument is the evidence. The code is spark/intent_classifier.py; the README’s Spark section has the local and cluster commands, if someone asks how to run it.

## Slide 7: More synthetic text made the model worse on real messages

*Presenter · about 1 minute*

**Say:** All three numbers are accuracy on Banking77’s official test messages, which no model trained on. Trained on the 10,003 original messages, we get 83.8%. Trained on our 10-million-row replayed log, 83.3%, because replaying the same sentences adds rows but no new information. Trained on the course’s 1.17 million new messages, accuracy on real messages fell to 70.7%. The synthetic messages are three to five times longer than real ones and share polite filler like “Any advice?” across every intent, so a word-based model learns the style, not the intent. The bottleneck isn’t Spark or data volume; it’s whether synthetic text looks real. Macro F1, which weights every intent equally, moves the same way: 0.838, 0.833, then 0.707.

**Why:** This is our scientific finding, and it backs up the professor’s own remark that synthetic text, such as Banking77 messages, is much harder to generate well than synthetic numbers. Saying “official test messages, which no model trained on” up front answers the obvious leakage question. The numbers are in spark/metrics/official_test.json and course_expanded_1.17M.json; the length comparison is in report/spark.pdf.

## Slide 8: The risk score catches flooding, not identity attacks

*Presenter · about 1 minute*

**Say:** Then we turned intent into fraud. Our risk score adds three signals: message length, the model’s uncertainty, and whether the predicted intent is about identity checks, security or moving money. We scored 860,000 unreviewed messages, of which 517, about 0.06%, were planted attacks. Combined, the score ranks attacks well, a ROC AUC of 0.965, above any single signal. In a 1,000-message review queue it catches all 261 flooding attacks, but none of the 256 identity attacks, because “my verification failed” looks exactly like a genuine customer question. Catching those needs each customer’s message history, which our data doesn’t have. The table shows each signal on its own: length alone scores 0.75, risky intent 0.84, and uncertainty alone is no better than random, yet together they reach 0.965. The whole scoring job over 860,000 messages took 29 seconds.

**Why:** Fraud detection is the vignette’s stated goal, so we measure it against ground truth instead of claiming it. Reporting the 0 out of 256 openly pre-empts the hardest question and shows the limit is the data, not the method. The weights are set by hand, not fitted; the code is spark/fraud_score.py and every number is in spark/metrics/fraud_score_team_log_906k.json.

## Slide 9: Memory followed model size, not row count

*Presenter · about 1 minute*

**Say:** We ran Spark with only 2 gigabytes of memory on purpose, so problems would show up cheaply, and they did. Memory followed the size of the model and how the data was split, not the number of rows. It crashed on just 13,000 messages because the model had 40 million weights, so we shrank the feature space. It crashed again at 2 million rows because the data sat in 200 partitions, each sending a full update every training step; two partitions per core fixed it and cut each step from 36 seconds to about 2. Scoring was 23 times too slow until we stored the weights densely. And the course’s 1.17-million-message file was the first input that genuinely needed more memory: 5 gigabytes, 33 minutes.

**Why:** The professor asked the Spark report to “summarize any ‘wrestling’ you’ve done with Spark”, and his discussion template includes “perhaps after some failed attempts”; this slide is that wrestling, each problem paired with its cause and fix. The full table is in report/spark.pdf, section 3; run times and memory settings are in the JSON files under spark/metrics/.

## Slide 10: Five times more rows took about twice as long

*Presenter · about 45 seconds*

**Say:** Here’s how the same script scaled, with no code changes. The original 13,000 messages took under 3 minutes; 2 million rows about 7; 10 million rows about 16. So five times more rows took about twice as long. Scoring, in blue, grows with the rows and ran at 22,000 to 25,000 messages a second on two cores; training grows more slowly because it only sees distinct reviewed messages. All of this ran in Spark’s local mode on one two-core machine, not yet on our EC2 cluster. Under each bar is how many distinct reviewed messages it trained on: 10,003, 65,110 and 189,739.

**Why:** The discussion template asks how long the run took and on how many worker nodes. We give the times and say plainly that there are no workers yet, rather than letting the audience assume a cluster. The times are t_total_s in spark/metrics/banking77_csv.json, test_log_2M.json and test_log_10M.json; the missing cluster run is listed in the README’s status table.

## Slide 11: What we built, and what we learned

*Presenter · about 45 seconds*

**Say:** To sum up. We built one PySpark script that trains and scores every input, from the 13,000 original messages to a 10-million-row log, just by changing a path. It reaches 83.8% intent accuracy on Banking77’s real test messages, but training on the course’s synthetic file dropped that to 70.7%. Our risk score ranks planted attacks well, a ROC AUC of 0.965, and catches every flooding attack, but none of the identity attacks. Three lessons: write Spark even for small data; our memory problems came mostly from model size and partitions, not row count; and synthetic text has to look like real text, or more of it hurts.

**Why:** Like a conference talk, we close by restating the main results and takeaways in one place, so the audience leaves with the numbers that matter. Each number repeats one from earlier slides (pipeline, accuracy, fraud), and the closing slide that follows carries the repo link for questions.

## Slide 12: Thank you

*Presenter · leave up during questions*

**Say:** Thank you for listening. We’re happy to take questions, and all the code, data notes and results are in the repo on screen.

**Why:** A clean closing slide keeps the repo link and our names visible for the whole Q&A, so the audience can find the work behind every number.
