# Final presentation: speaker script

Catching Fraud in the Chat Box · DSAN 6000 · Yixuan He, Lanbin Fan, Zizheng Wang, Ken Qin

Slides: [`final_presentation_slides.pdf`](final_presentation_slides.pdf). Target length: about 12 minutes. Slide 13 is a backup glossary.

## Slide 1: Catching Fraud in the Chat Box

[Speaker: Ken Qin, about 30 seconds]

Good afternoon, everyone. We’re Yixuan, Lanbin, Zizheng and I’m Ken. Our project is called “Catching Fraud in the Chat Box.”

We worked with the Banking77 dataset: customer messages to a bank’s chatbot, each tagged with one of 77 intents, such as “card arrival” or “request refund.” We built a Spark pipeline on AWS that keeps an intent model up to date as new messages arrive, and uses it to rank messages for a fraud reviewer.

I’ll start with the problem and the architecture. Yixuan will walk through our data, Zizheng covers the Spark pipeline and the model results, and Lanbin covers what we wrestled with in Spark, how it scaled, and where we go next.

## Slide 2: A bank’s chatbot stream is huge, constant and almost entirely unreviewed

[Speaker: Ken Qin, about 1 minute]

Here’s the situation from the course vignette. A bank has a chatbot on its website, and it wants to raise its fraud detection rate: how often it catches people using the chatbot to get around checks a human agent would make.

Banking77 gives us 13,083 real customer messages, each labelled with one of 77 intents. That’s a clean, fully labelled dataset, and it’s small: about one megabyte.

A real chatbot stream looks nothing like that. It’s huge, it never stops, and almost none of it is labelled. In our simulation only about 5% of messages ever get reviewed by a person; the rest arrive with an empty label.

So the problem has two parts. First, keep an intent model up to date as reviewed messages trickle in. Second, use that model, plus other signals, to rank the 95% of unreviewed messages so a fraud reviewer looks at the riskiest ones first.

## Slide 3: From the chatbot’s database to a fraud review queue

[Speaker: Ken Qin, about 1 minute 15 seconds]

This is the whole pipeline, following the course’s OLTP-to-OLAP structure, in five stages.

Stage one is the source: the chatbot’s transactional database. Every message is one row, with a message ID, the intent label, the text and the time it arrived in UTC. The label stays empty until a person reviews the message. For the project we simulate this database with our generator: three branches over 90 days.

Stage two is ingest. We never run analytics on the live database; instead we copy it out in micro-batch snapshots. Our EDA showed the three branches are busiest at 6 p.m., 10 a.m. and 2 a.m. UTC, so there’s no single quiet time. Each branch gets its own snapshot schedule.

Stage three is storage: an S3 data lake in Parquet, partitioned by date and branch, which gives 270 folders and about 2 gigabytes. We chose a lake over a warehouse because the message text is messy and keeps changing. On top of the lake, we use Polars and DuckDB for exploration and Athena with Glue for ad-hoc SQL.

Stage four, in blue, is Spark on EC2. It trains the intent model on reviewed messages, using TF-IDF features and logistic regression, scores every unreviewed message, and keeps the attack patterns we planted out of training.

Stage five serves the results: intent and confidence for every message, a review queue ranked by fraud risk, and weekly drift alerts per intent. And the orange loop closes the circle: when a reviewer labels a message, that label goes into the next training run.

With that, I’ll hand over to Yixuan for the data.

## Slide 4: We replayed Banking77 into a 44.5-million-row production log

[Speaker: Yixuan He, about 1 minute]

Thanks, Ken. Because Banking77 is only about one megabyte, we built a simulated production log from it. Our generator replays the original messages with small changes, spreads them across three bank branches (Washington DC, Addis Ababa and Yuzhno-Sakhalinsk), and gives each message a timestamp that follows that branch’s local business hours.

The result is 44.5 million messages over 90 days: about two gigabytes of Parquet on S3, in 270 partitions, one per date and branch. Just like a real stream, only 5% of the rows carry a label.

Each row has a message ID, the label, the text, the received time, and one extra column, injected_type, that marks patterns we planted on purpose so we can evaluate against them. There are three: token flooding, where someone pastes an extremely long message to overwhelm the chatbot; identity-check failures followed by a request to move money; and a vocabulary drift on one intent, based on the vignette’s Zimbabwe-gold example.

The generator is deterministic, so any of us can rebuild the exact same log in our own AWS account.

## Slide 5: Two EDA findings that changed our design

[Speaker: Yixuan He, about 1 minute 15 seconds]

Our exploratory analysis changed the design in two places.

On the left is message volume by hour of day, in each branch’s own time zone. All three branches peak around 1 p.m. local time. But the branches are 11 and 16 hours apart, so in UTC those peaks fall at 6 p.m., 10 a.m. and 2 a.m. Our proposal said we would take snapshots at the low point of the combined traffic, and this chart shows there isn’t one: some branch is always busy. So snapshots are scheduled per branch, at each branch’s own quiet hours.

On the right is the drift we planted, based on the vignette’s example of Zimbabwe switching to a new currency, “Zimbabwe gold.” It affects one intent, supported cards and currencies. Until late October none of the reviewed messages on that intent use the new wording; five weeks later 69% do.

The important point is that this is invisible in the overall numbers. One intent out of 77 shifting barely moves total accuracy, so a monitor that only watches a single global metric would miss it. That’s why our pipeline writes a confidence table per intent, per week.

## Slide 6: At 2 GB, local engines beat Athena

[Speaker: Yixuan He, about 1 minute]

Before Spark, we compared three query engines on the same question: how many messages, and how many reviewed messages, per branch. We ran it on the same Parquet files in S3, once over all 90 days and once over a three-week slice.

Polars and DuckDB, running on one machine, both got much faster on the slice: 6.3 times faster in Polars and 3.4 times in DuckDB, because partitioning by date lets them skip whole folders.

Athena didn’t speed up at all, and the reason is interesting. Counting all 44.5 million rows, Athena read only 5.9 megabytes out of almost 2 gigabytes on disk, because Parquet hands it only the two columns the query needs. So Athena isn’t spending its time scanning. It’s spending about 3.9 seconds on fixed serverless start-up, every time.

At our size, that overhead dominates and the local engines win. At a hundred times this size, Athena’s scan-what-you-need model would win instead. Next, Zizheng will show the Spark pipeline.

## Slide 7: One PySpark script handles every input

[Speaker: Zizheng Wang, about 1 minute]

Thanks, Yixuan. Our modelling is one PySpark script, and the key design choice is that it doesn’t care how big the input is. Pointing it at new data means changing one path.

Step one reads either our Parquet log or the course’s new 1.17-million-message file. Step two routes the rows: reviewed messages become training data, unreviewed ones get scored, and the attack messages we planted are kept out of training, because their labels don’t describe their text.

Step three turns text into features: single words and pairs of words, weighted by TF-IDF and hashed into 32,768 buckets each. In plain words, TF-IDF counts words but gives rare, telling words like “refund” more weight than common ones like “my”. Step four is a multinomial logistic regression over the 77 intents. Step five writes every message’s predicted intent and confidence to Parquet, partitioned by date and branch, plus the weekly per-intent confidence table for drift.

The command at the bottom is all it takes to run it on a cluster against S3.

One more design point: the only things that ever come back to the driver are a 77-by-77 table of counts and a few totals. Nothing in the code assumes the data fits in memory. Lanbin will now talk about what happened when we actually ran it.

## Slide 8: Memory followed model size, not row count

[Speaker: Lanbin Fan, about 1 minute 15 seconds]

Thanks, Zizheng. We deliberately ran Spark with only 2 gigabytes of memory, so that problems would show up before we pay for a cluster. They did, and the lesson was surprising: memory depended on the size of the model and how the data was split up, not on how many rows we had.

First, the job crashed on the original 13,000 messages. The model had about 40 million weights (half a million features times 77 intents), and Spark keeps several copies while training. Shrinking the feature space to 32,768 buckets per feature type fixed it.

Second, at 2 million rows it crashed again, and each training step took 36 seconds. After a group-by, the data sat in Spark’s default 200 partitions, and every partition sends back a full-size update on every step. Two partitions per core brought each step down to 2 or 3 seconds.

Third, scoring was 23 times slower than it should be. Buckets the model never saw get exactly zero weight, so Spark stored the weights as a sparse matrix, and scoring each message walked the whole thing. Storing them densely took 20,000 messages from 39 seconds to under 2, with identical predictions.

Fourth, the course’s new 1.17-million-message file was the first input that genuinely needed more than 2 gigabytes. That’s exactly where the cluster comes in.

## Slide 9: Five times more rows took about twice as long

[Speaker: Lanbin Fan, about 1 minute]

Here is how the same script scaled, with no code changes between runs. Each bar is total running time, split into training in grey, scoring in blue, and everything else.

On the original 13,000 messages, the whole job took under three minutes. On a 2-million-row log it took about seven minutes, and on a 10-million-row log about 16 minutes. So five times more rows took about twice as long, not five times.

Two things explain that. Scoring, the blue part, does grow with the number of rows, about 4.4 times here, and it ran at 22,000 to 25,000 messages a second on just two cores. Training grows much more slowly, only 1.6 times, because it only sees distinct reviewed messages, not every row.

To be clear about the setup: all of these runs were on a single two-core machine with 2 gigabytes of memory. Running the same script on our EC2 cluster against the full 44.5-million-row log is our next step. Zizheng will now talk about what these models actually learned.

## Slide 10: More synthetic text made the model worse on real messages

[Speaker: Zizheng Wang, about 1 minute 15 seconds]

This is our most interesting result. All three numbers are accuracy on the same thing: Banking77’s official test messages, which were never used for training.

Trained on just the 10,003 original messages, our model gets 83.8%. Trained on our 10-million-row replayed log, it gets 83.3%: the extra rows added no new information, because our replay mostly repeats the same sentences with small changes.

Then the course released a much bigger file: 1.17 million messages, all of them different. We expected that to help. Instead, accuracy on real messages dropped to 70.7%.

When we looked at the data, the reason was clear. The synthetic messages are three to five times longer than real ones: a median of 158 to 226 characters, against 45 for real customer messages. And they’re padded with the same polite filler in every intent, phrases like “Any advice?” or “Is this something support can help with?” A word-count model like ours learns that synthetic writing style, and real customers don’t write that way.

So the bottleneck isn’t Spark or the amount of data; it’s whether synthetic text looks like real text. Fixing that is one of our next steps.

## Slide 11: Low confidence flags some attacks, not all

[Speaker: Zizheng Wang, about 1 minute]

So how does an intent model help with fraud? We scored a 900,000-row log from our generator, which includes the attack patterns we planted, and compared the model’s confidence.

Ordinary messages get a mean confidence of 0.98: the model is usually sure what the customer wants.

Our planted identity attacks, where someone fails an identity check and then asks to move all their money, get noticeably lower confidence, 0.77. Those messages don’t fit cleanly into any normal intent, and low confidence picks that up.

But the token-flooding attacks, extremely long messages meant to overwhelm the chatbot, get a confidence of 1.00. The model is completely sure, and completely wrong to be. So confidence alone would miss them.

That’s why our fraud-risk score doesn’t rely on any one signal. It combines intent confidence, message length, and risky sequences of intents, like a failed verification followed by a transfer request. Messages with the highest scores go to the top of the reviewer’s queue.

One honest caveat: there are no real fraud labels in Banking77, so these are patterns we planted ourselves. Lanbin will close with what we learned and what comes next.

## Slide 12: What we learned, and what comes next

[Speaker: Lanbin Fan, about 1 minute]

To wrap up, three lessons.

First, write Spark even when your data looks small. Our first dataset was one megabyte, but because the code was Spark from the start, every bigger dataset, including the course’s new file, dropped in by changing one path.

Second, in Spark, memory followed the size of the model and how the data was partitioned, not the number of rows. Every crash we hit came from one of those two.

Third, synthetic text has to look like real text. A million extra messages written in the wrong style made our model worse, not better.

Before the final report, we have three things to do. We’ll run the same job on our EC2 cluster, on the full 44.5-million-row log and on the course file, with one, two and four workers, so we can measure real distributed speed-up. We’ll try to close the synthetic gap by giving the original messages more weight and stripping the shared filler, always testing on real messages. And we’ll add Spark NLP sentence embeddings, which need Spark 4.1.2, together with the combined fraud-risk score.

All our code and reports are in the GitHub repository on screen. Thank you, and we’re happy to take questions.

## Slide 13: Glossary: the terms in plain words

[Backup slide: not part of the 12-minute talk]

Keep this slide after the closing slide. If someone in the audience asks what a term means, such as OLTP, Parquet, a shuffle or TF-IDF, jump here and read the one-line definition.
