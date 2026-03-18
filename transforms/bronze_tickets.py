"""
Bronze Layer Transform: Raw IT Ticket Ingestion
================================================
Reads the raw it_tickets.csv upload and produces a typed, minimally-cleaned
dataset.  No business logic here — full fidelity to source is preserved.

Input:  /it-triage/raw/it_tickets          (uploaded CSV)
Output: /it-triage/bronze/tickets
"""

from transforms.api import transform_df, Input, Output
from pyspark.sql import functions as F
from pyspark.sql import types as T


SCHEMA = T.StructType([
    T.StructField("ticket_id",          T.StringType(),    False),
    T.StructField("created_at",         T.StringType(),    True),
    T.StructField("submitter_name",     T.StringType(),    True),
    T.StructField("submitter_email",    T.StringType(),    True),
    T.StructField("department",         T.StringType(),    True),
    T.StructField("category",           T.StringType(),    True),
    T.StructField("subcategory",        T.StringType(),    True),
    T.StructField("priority",           T.StringType(),    True),
    T.StructField("status",             T.StringType(),    True),
    T.StructField("assigned_agent",     T.StringType(),    True),
    T.StructField("description",        T.StringType(),    True),
    T.StructField("resolution_hours",   T.DoubleType(),    True),
    T.StructField("satisfaction_score", T.IntegerType(),   True),
])


@transform_df(
    Output("/it-triage/bronze/tickets"),
    raw=Input("/it-triage/raw/it_tickets"),
)
def compute(raw):
    df = raw.dataframe(schema=SCHEMA)

    df = (
        df
        # Parse created_at to proper timestamp
        .withColumn("created_at", F.to_timestamp("created_at", "yyyy-MM-dd HH:mm:ss"))
        # Trim whitespace from text fields
        .withColumn("department",  F.trim(F.col("department")))
        .withColumn("category",    F.trim(F.col("category")))
        .withColumn("subcategory", F.trim(F.col("subcategory")))
        .withColumn("status",      F.trim(F.col("status")))
        .withColumn("priority",    F.trim(F.col("priority")))
        # Drop rows missing the primary key or the core description
        .filter(F.col("ticket_id").isNotNull())
        .filter(F.col("description").isNotNull() & (F.trim(F.col("description")) != ""))
        # Pipeline metadata
        .withColumn("_ingested_at",       F.current_timestamp())
        .withColumn("_pipeline_version",  F.lit("1.0.0"))
    )

    return df
