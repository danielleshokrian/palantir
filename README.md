# IT Ticket Triage & Root Cause System
### Built on Palantir Foundry + AIP

> **Problem:** IT teams at mid-to-large organisations spend the majority of their support hours on a small number of repetitive, predictable issue categories. At the Metropolitan Opera, for example, password resets alone account for nearly 30% of all IT tickets — yet each one takes an agent ~18 minutes to resolve manually.

> **Solution:** An AI-powered workflow that ingests IT support tickets, automatically clusters issues by type and department, surfaces root causes with actionable recommendations, and ranks automation opportunities by projected annual time savings.

---

## Who Is This For?

| User | What They Get |
|------|--------------|
| **IT Manager** | Monday-morning brief, SLA trends, top action items |
| **IT Analysts** | Live triage queue with AI pre-classification, root-cause drill-downs |
| **CTO / Director** | Automation opportunity rankings with ROI projections |

---

## Architecture

```
Raw CSV Upload (it_tickets.csv)
         │
         ▼
┌─────────────────────┐
│  Bronze Transform   │  Type-cast, deduplicate, null-drop
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  Silver Transform   │  Time features, urgency score, SLA breach flag,
│                     │  repeat-submitter detection, category_key
└────────┬────────────┘
         │
    ┌────┴──────────────┐
    ▼                   ▼
┌──────────────┐  ┌──────────────────────────┐
│ Gold:        │  │ Gold:                    │
│ Ticket       │  │ Automation               │
│ Clusters     │  │ Opportunities            │
└──────┬───────┘  └───────────┬──────────────┘
       │                      │
       └────────────┬─────────┘
                    ▼
         ┌──────────────────┐
         │  Ontology Layer  │  ITTicket, TicketCluster,
         │                  │  AutomationOpportunity
         └────────┬─────────┘
                  │
                  ▼
         ┌──────────────────┐
         │  AIP Logic       │  5 TypeScript functions:
         │  Functions       │  classify, root-cause, automation plan,
         │                  │  weekly brief, chat
         └────────┬─────────┘
                  │
                  ▼
         ┌──────────────────┐
         │  Workshop App    │  5 pages: Overview, Root Cause,
         │  (5 pages)       │  Automation, Live Triage, Manager Brief
         └──────────────────┘
```

---

## Files

```
palantir/
├── data/
│   ├── generate_tickets.py     # Generates 2,000 sample IT tickets
│   └── it_tickets.csv          # Generated sample dataset (upload to Foundry)
│
├── transforms/
│   ├── bronze_tickets.py       # Raw ingestion + typing
│   ├── silver_tickets.py       # Enrichment (time features, SLA, urgency)
│   ├── gold_ticket_clusters.py # Aggregation by issue type + department
│   └── gold_automation_opportunities.py  # Ranked automation candidates
│
├── functions/
│   ├── functions.yml           # AIP Logic function manifest
│   └── src/
│       └── ticketTriage.ts     # 5 AI functions (Claude-powered)
│
├── ontology/
│   └── object_types.yml        # ITTicket, TicketCluster, AutomationOpportunity
│
└── workshop/
    └── app_config.json         # Full Workshop application layout (5 pages)
```

---

## Key Findings from Sample Data

| Insight | Value |
|---------|-------|
| Password Resets share of all tickets | **29%** |
| Est. annual agent-hours wasted on password resets | **~174 hrs** |
| Fixing this with Azure SSPR (self-service) | **~139 hrs saved/yr** |
| WiFi outage tickets concentrated in | Production + Stage Management depts |
| Avg resolution time for Critical tickets | 2–6 hrs |

---

## Workshop Pages

### 1. Overview
KPI metrics, weekly volume trend, category donut chart, department × issue-type heatmap. Fully filterable by department, category, priority, and date range.

### 2. Root Cause Analysis
Select any ticket cluster → Claude instantly generates:
- A headline finding
- 2–3 sentence root-cause analysis
- 3–5 immediate action items
- A long-term fix recommendation
- AI confidence level

### 3. Automation Opportunities
Ranked table of automation candidates by `opportunity_score`. Click any row → Claude generates a full implementation plan with steps, tools, ROI, and risks. Export as PDF or push to Jira.

### 4. Live Ticket Triage
Open ticket queue sorted by urgency. Click any ticket → Claude auto-classifies it (category, sub-category, suggested priority, guidance for the agent). One-click to accept classification or assign to yourself.

### 5. Manager Brief
One-click Monday-morning digest comparing this week to the prior 4-week average. Includes sentiment indicator, top action item, and a free-form AIP chat panel for ad-hoc questions.

---

## Foundry Setup Steps

1. **Upload data** — run `python data/generate_tickets.py`, upload `data/it_tickets.csv` to `/it-triage/raw/it_tickets`
2. **Register transforms** — import `transforms/` directory into a Foundry Pipeline Builder project
3. **Run pipeline** — execute Bronze → Silver → Gold transforms in order
4. **Deploy ontology** — import `ontology/object_types.yml` into the Ontology Manager
5. **Deploy functions** — import `functions/` into an AIP Logic project and publish
6. **Build Workshop** — create a new Workshop application and import `workshop/app_config.json`
7. **Wire functions** — in each AIP action panel, bind the function names to your deployed AIP Logic project

---

## Why This Problem, Why Now

Every performing-arts organisation runs on tight margins with lean IT teams. A single FDE (Full Deployment Engineer) can support hundreds of staff across departments — but only if they're not drowning in repetitive tickets.

The data tells a clear story: **29% of tickets are password resets, 12% are WiFi outages concentrated in two departments.** These aren't random — they're signals of systemic process gaps that can be permanently closed with automation. This tool gives the IT lead the evidence and the plan to do exactly that.

---

*Built for the Palantir Forward Deployment Engineer application — March 2025*
