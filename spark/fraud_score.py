"""Fraud-risk score and review queue, in PySpark.

Reads the predictions/ written by intent_classifier.py (one row per unreviewed
message, with pred_intent and confidence) and gives every message a risk score
from three signals:

  * length      message over --long-chars characters (token flooding)
  * uncertainty 1 - confidence of the intent model
  * risky       predicted intent is about identity checks, security or moving money

    risk = w_len * long + w_unc * (1 - confidence) + w_risky * risky

It writes the top --queue-size messages as review_queue/ and, when the log has
injected_type, measures how well the score finds the planted attacks
(token_flooding, identity_fail_transfer) against each single signal on its own.
The weights are set by hand, not fitted, and the planted attacks are simple, so
these numbers show the mechanism works rather than how it would do on real fraud.
"""
import argparse
import json
import time

from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

RISKY_INTENTS = [
    # identity checks
    "unable_to_verify_identity", "verify_my_identity", "why_verify_identity",
    "verify_source_of_funds",
    # account security
    "compromised_card", "lost_or_stolen_card", "lost_or_stolen_phone",
    "passcode_forgotten", "pin_blocked", "change_pin",
    # moving money
    "cancel_transfer", "declined_transfer", "failed_transfer", "pending_transfer",
    "transfer_into_account", "transfer_not_received_by_recipient", "transfer_timing",
]
ATTACKS = ["token_flooding", "identity_fail_transfer"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions", required=True, help="predictions/ from intent_classifier.py")
    ap.add_argument("--out", required=True)
    ap.add_argument("--metrics", required=True)
    ap.add_argument("--long-chars", type=int, default=999)
    ap.add_argument("--w-len", type=float, default=0.5)
    ap.add_argument("--w-unc", type=float, default=0.3)
    ap.add_argument("--w-risky", type=float, default=0.2)
    ap.add_argument("--queue-size", type=int, default=1000)
    args = ap.parse_args()

    spark = SparkSession.builder.appName("banking77-fraud-score").getOrCreate()
    t0 = time.time()
    pred = spark.read.option("basePath", args.predictions).parquet(args.predictions)

    scored = (pred
              .withColumn("is_long", (F.length("text") > args.long_chars).cast("double"))
              .withColumn("uncertainty", 1.0 - F.col("confidence"))
              .withColumn("is_risky", F.col("pred_intent").isin(RISKY_INTENTS).cast("double"))
              .withColumn("risk", args.w_len * F.col("is_long")
                          + args.w_unc * F.col("uncertainty")
                          + args.w_risky * F.col("is_risky")))
    scored = scored.cache()
    n = scored.count()

    queue = (scored.orderBy(F.desc("risk"), F.asc("confidence"))
             .limit(args.queue_size)
             .select("msg_id", "received", "branch", "text", "pred_intent",
                     "confidence", "is_long", "is_risky", "risk", "injected_type"))
    queue.coalesce(1).write.mode("overwrite").parquet(f"{args.out}/review_queue")

    m = {"rows_scored": n, "queue_size": args.queue_size,
         "weights": {"length": args.w_len, "uncertainty": args.w_unc, "risky_intent": args.w_risky},
         "long_chars": args.long_chars}

    if "injected_type" in scored.columns:
        lab = scored.withColumn("attack", F.col("injected_type").isin(ATTACKS).cast("double"))
        lab = lab.fillna({"attack": 0.0})
        n_pos = int(lab.agg(F.sum("attack")).first()[0])
        m["attacks"] = n_pos
        m["attack_rate"] = n_pos / n

        ev = BinaryClassificationEvaluator(labelCol="attack")
        signals = {"combined": "risk", "length_only": "is_long",
                   "uncertainty_only": "uncertainty", "risky_intent_only": "is_risky"}
        m["roc_auc"], m["pr_auc"] = {}, {}
        for name, col in signals.items():
            d = lab.select(F.col(col).alias("rawPrediction"), "attack")
            m["roc_auc"][name] = ev.setMetricName("areaUnderROC").evaluate(d)
            m["pr_auc"][name] = ev.setMetricName("areaUnderPR").evaluate(d)

        # What a reviewer sees: the top K messages, K = number of planted attacks
        # and K = the queue size. Recall per attack type at each.
        for k in sorted({n_pos, args.queue_size}):
            top = lab.orderBy(F.desc("risk"), F.asc("confidence")).limit(k)
            row = top.agg(F.sum("attack").alias("hits")).first()
            per = {r["injected_type"]: r["count"] for r in
                   top.where(F.col("attack") == 1).groupBy("injected_type").count().collect()}
            tot = {r["injected_type"]: r["count"] for r in
                   lab.where(F.col("attack") == 1).groupBy("injected_type").count().collect()}
            m[f"top_{k}"] = {"precision": row.hits / k, "recall": row.hits / n_pos,
                             "recall_by_type": {t: per.get(t, 0) / tot[t] for t in tot}}

    m["t_total_s"] = round(time.time() - t0, 1)
    json.dump(m, open(args.metrics, "w"), indent=2)
    print(json.dumps(m, indent=2))
    spark.stop()


if __name__ == "__main__":
    main()
