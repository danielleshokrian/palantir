"""
Silver Layer Transform: Ticket Enrichment
==========================================
Adds derived features used by downstream analytics and AIP Logic:
  - Normalised category taxonomy
  - Urgency score (priority × recency)
  - Time-of-day / day-of-week bands for pattern detection
  - is_repeat_submitter flag (>1 ticket in 30-day window)
  - SLA breach flag based on priority thresholds
  - description_length as a proxy for ticket complexity

Input:  /it-triage/bronze/tickets
Output: /it-triage/silver/tickets
"""

from transforms.api import transform_df, Input, Output
from pyspark.sql import functions as F, Window


# SLA targets in hours by priority
SLA_HOURS = {"Critical": 4, "High": 8, "Medium": 24, "Low": 72}


@transform_df(
    Output("/it-triage/silver/tickets"),
    bronze=Input("/it-triage/bronze/tickets"),
)
def compute(bronze):
    df = bronze.dataframe()

    # ------------------------------------------------------------------
    # Time features
    # ------------------------------------------------------------------
    df = (
        df
        .withColumn("created_date",    F.to_date("created_at"))
        .withColumn("created_hour",    F.hour("created_at"))
        .withColumn("created_dow",     F.dayofweek("created_at"))   # 1=Sun … 7=Sat
        .withColumn("created_month",   F.month("created_at"))
        .withColumn("created_quarter", F.quarter("created_at"))
        .withColumn("time_of_day",
            F.when(F.col("created_hour").between(6,  11), "Morning")
             .when(F.col("created_hour").between(12, 17), "Afternoon")
             .when(F.col("created_hour").between(18, 21), "Evening")
             .otherwise("Night"))
        .withColumn("is_weekend",
            F.col("created_dow").isin([1, 7]))
    )

    # ------------------------------------------------------------------
    # Urgency score  (Critical=4, High=3, Medium=2, Low=1)
    # ------------------------------------------------------------------
    df = df.withColumn("urgency_score",
        F.when(F.col("priority") == "Critical", 4)
         .when(F.col("priority") == "High",     3)
         .when(F.col("priority") == "Medium",   2)
         .otherwise(1)
    )

    # ------------------------------------------------------------------
    # SLA breach flag
    # ------------------------------------------------------------------
    sla_map = F.create_map(
        *[item for pair in [(F.lit(k), F.lit(v)) for k, v in SLA_HOURS.items()]
          for item in pair]
    )
    df = (
        df
        .withColumn("sla_target_hours", sla_map[F.col("priority")])
        .withColumn("sla_breached",
            F.when(F.col("status").isin(["Resolved", "Closed"]),
                   F.col("resolution_hours") > F.col("sla_target_hours"))
             .otherwise(False))
    )

    # ------------------------------------------------------------------
    # Description length (complexity proxy)
    # ------------------------------------------------------------------
    df = df.withColumn("description_length", F.length("description"))

    # ------------------------------------------------------------------
    # Repeat submitter flag: same email, >1 ticket in any rolling 30-day window
    # ------------------------------------------------------------------
    w30 = (
        Window.partitionBy("submitter_email")
              .orderBy(F.col("created_at").cast("long"))
              .rangeBetween(-30 * 86400, 0)
    )
    df = (
        df
        .withColumn("tickets_last_30d", F.count("ticket_id").over(w30))
        .withColumn("is_repeat_submitter", F.col("tickets_last_30d") > 1)
    )

    # ------------------------------------------------------------------
    # Normalised category key (used as cluster seed)
    # ------------------------------------------------------------------
    df = df.withColumn(
        "category_key",
        F.regexp_replace(F.lower(F.concat_ws("_", "category", "subcategory")), r"[^a-z0-9_]", "_")
    )

    return df.drop("_ingested_at", "_pipeline_version")   # re-added below
