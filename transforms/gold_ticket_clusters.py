"""
Gold Layer Transform: Ticket Cluster Aggregations
==================================================
Produces one row per (category_key, department, month) summarising
volume, SLA performance, resolution time, and satisfaction trends.

This is the primary dataset powering the Workshop dashboard and the
AIP-generated root-cause narratives.

Input:  /it-triage/silver/tickets
Output: /it-triage/gold/ticket_clusters
"""

from transforms.api import transform_df, Input, Output
from pyspark.sql import functions as F


@transform_df(
    Output("/it-triage/gold/ticket_clusters"),
    silver=Input("/it-triage/silver/tickets"),
)
def compute(silver):
    df = silver.dataframe()

    clusters = (
        df.groupBy(
            "category",
            "subcategory",
            "category_key",
            "department",
            "created_month",
            "created_quarter",
        )
        .agg(
            F.count("ticket_id")                        .alias("ticket_count"),
            F.countDistinct("submitter_email")          .alias("unique_submitters"),
            F.avg("resolution_hours")                   .alias("avg_resolution_hours"),
            F.percentile_approx("resolution_hours", 0.5).alias("median_resolution_hours"),
            F.avg("satisfaction_score")                 .alias("avg_satisfaction"),
            F.sum(F.col("sla_breached").cast("int"))    .alias("sla_breaches"),
            F.avg("urgency_score")                      .alias("avg_urgency"),
            F.sum(F.col("is_repeat_submitter").cast("int")).alias("repeat_submitter_tickets"),
            F.count_if(F.col("status") == "Open")       .alias("open_tickets"),
            F.count_if(F.col("status") == "In Progress").alias("in_progress_tickets"),
            F.count_if(F.col("status").isin(["Resolved", "Closed"])).alias("closed_tickets"),
            F.min("created_at")                         .alias("first_seen"),
            F.max("created_at")                         .alias("last_seen"),
        )
    )

    # Derived: breach rate, resolution rate, automability score
    clusters = (
        clusters
        .withColumn("sla_breach_rate",
            F.round(F.col("sla_breaches") / F.col("ticket_count"), 4))
        .withColumn("resolution_rate",
            F.round(F.col("closed_tickets") / F.col("ticket_count"), 4))
        # Automability: high volume + repetitive (low urgency variance) → good automation candidate
        # Score 0–100, capped at 100
        .withColumn("automability_score",
            F.least(
                F.lit(100),
                F.round(
                    (F.col("ticket_count") * 0.4)
                    + (F.col("repeat_submitter_tickets") / F.col("ticket_count") * 30)
                    + ((F.lit(5) - F.col("avg_urgency")) * 6),
                    1
                )
            )
        )
        .withColumn("cluster_id",
            F.sha2(
                F.concat_ws("|", "category_key", "department",
                            F.col("created_month").cast("string")),
                256
            )
        )
    )

    return clusters.orderBy(F.desc("ticket_count"))
