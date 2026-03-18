"""
Gold Layer Transform: Automation Opportunity Rankings
=====================================================
Identifies the top automation candidates org-wide by rolling up
cluster-level signals into a single ranked table.

Logic:
  1. Aggregate across all months to get lifetime totals per (subcategory, dept)
  2. Estimate annualised ticket volume and agent-hours wasted
  3. Rank by automability_score × estimated_annual_hours_saved
  4. Classify recommended automation type

Input:  /it-triage/gold/ticket_clusters
Output: /it-triage/gold/automation_opportunities
"""

from transforms.api import transform_df, Input, Output
from pyspark.sql import functions as F, Window

# Rough cost assumptions (editable by IT manager in Workshop)
AVG_AGENT_MINUTES_PER_TICKET = 18   # minutes to handle one ticket manually
MONTHS_IN_DATASET = 14              # Jan 2024 – Mar 2025

# Automation type rules: (subcategory keyword → action)
AUTOMATION_MAP = {
    "Password Reset":     ("Self-Service Portal / Azure SSPR",       "Quick Win"),
    "VPN":                ("Automated VPN client re-provisioning",   "Medium Effort"),
    "WiFi Outage":        ("Network monitoring alert + auto-restart", "Medium Effort"),
    "Printer":            ("Remote print queue flush script",         "Quick Win"),
    "Ticketing System":   ("Health-check monitor + auto-escalation",  "Medium Effort"),
    "Office":             ("AI-assisted triage + knowledge base bot", "Medium Effort"),
    "Laptop / Desktop":   ("Remote diagnostics + self-heal scripts",  "Long Term"),
    "Audio / Visual":     ("Scheduled AV health checks",              "Long Term"),
    "Phishing":           ("Email gateway auto-quarantine",           "Quick Win"),
    "New Hire Setup":     ("Automated onboarding runbook",            "Medium Effort"),
}


@transform_df(
    Output("/it-triage/gold/automation_opportunities"),
    clusters=Input("/it-triage/gold/ticket_clusters"),
)
def compute(clusters):
    df = clusters.dataframe()

    # Roll up across months
    agg = (
        df.groupBy("category", "subcategory", "category_key")
        .agg(
            F.sum("ticket_count")              .alias("total_tickets"),
            F.sum("sla_breaches")              .alias("total_sla_breaches"),
            F.avg("avg_resolution_hours")      .alias("avg_resolution_hours"),
            F.avg("avg_satisfaction")          .alias("avg_satisfaction"),
            F.avg("automability_score")        .alias("automability_score"),
            F.countDistinct("department")      .alias("departments_affected"),
            F.collect_set("department")        .alias("affected_departments"),
            F.sum("repeat_submitter_tickets")  .alias("total_repeat_tickets"),
        )
    )

    # Annualised volume projection
    agg = agg.withColumn(
        "projected_annual_tickets",
        F.round(F.col("total_tickets") / F.lit(MONTHS_IN_DATASET) * 12)
    )

    # Agent-hours saved if automated (assume 80% deflection rate)
    agg = agg.withColumn(
        "estimated_annual_hours_saved",
        F.round(
            F.col("projected_annual_tickets") * 0.80
            * F.lit(AVG_AGENT_MINUTES_PER_TICKET) / 60.0,
            1
        )
    )

    # Composite opportunity score
    agg = agg.withColumn(
        "opportunity_score",
        F.round(
            F.col("automability_score") * 0.5
            + F.col("estimated_annual_hours_saved") * 0.3
            + F.col("departments_affected") * 2,
            1
        )
    )

    # Map automation recommendations
    automation_action_map = F.create_map(
        *[item for pair in [
            (F.lit(k), F.lit(v[0])) for k, v in AUTOMATION_MAP.items()
          ] for item in pair]
    )
    automation_effort_map = F.create_map(
        *[item for pair in [
            (F.lit(k), F.lit(v[1])) for k, v in AUTOMATION_MAP.items()
          ] for item in pair]
    )

    agg = (
        agg
        .withColumn("recommended_automation", automation_action_map[F.col("subcategory")])
        .withColumn("implementation_effort",  automation_effort_map[F.col("subcategory")])
        .withColumn("recommended_automation",
            F.coalesce("recommended_automation", F.lit("Review manually with IT lead")))
        .withColumn("implementation_effort",
            F.coalesce("implementation_effort", F.lit("Long Term")))
    )

    # Rank
    w = Window.orderBy(F.desc("opportunity_score"))
    agg = (
        agg
        .withColumn("rank", F.rank().over(w))
        .withColumn("opportunity_id", F.sha2(F.col("category_key"), 256))
    )

    return agg.orderBy("rank")
