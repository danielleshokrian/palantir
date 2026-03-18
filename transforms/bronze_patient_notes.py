"""
Bronze Layer Transform: Raw Patient Notes Ingestion
===================================================
Ingests raw PMC patient notes CSV and applies minimal cleaning:
  - Drops fully-null rows
  - Standardises column names
  - Preserves raw text for traceability

Dataset: PMC_Patient_clean.csv (sourced from Zhao et al. 2022)
Output: bronze_patient_notes (Foundry dataset)
"""

from transforms.api import transform_df, Input, Output
from pyspark.sql import functions as F
from pyspark.sql.types import StringType


@transform_df(
    Output("/clinical-decision-support/bronze/patient_notes"),
    raw=Input("/clinical-decision-support/raw/PMC_Patient_clean"),
)
def compute(raw):
    df = raw.dataframe()

    # Normalise column names: lowercase, replace spaces with underscores
    df = df.toDF(*[c.strip().lower().replace(" ", "_") for c in df.columns])

    # Required columns expected from PMC dataset
    expected_cols = {"patient_id", "patient_uid", "title", "patient", "age", "sex", "note"}
    missing = expected_cols - set(df.columns)
    present = [c for c in df.columns if c in expected_cols or c not in missing]
    df = df.select(present)

    # Drop rows where the core note text is null
    note_col = next((c for c in df.columns if "note" in c or "patient" in c), df.columns[0])
    df = df.filter(F.col(note_col).isNotNull() & (F.trim(F.col(note_col)) != ""))

    # Add ingestion metadata
    df = (
        df.withColumn("_ingestion_timestamp", F.current_timestamp())
          .withColumn("_source", F.lit("PMC_Patient_clean.csv"))
          .withColumn("_pipeline_version", F.lit("1.0.0"))
    )

    return df
