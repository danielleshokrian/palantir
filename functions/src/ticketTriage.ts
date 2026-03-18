/**
 * AIP Logic Functions – IT Ticket Triage & Root Cause System
 * ===========================================================
 * These functions are deployed to Palantir AIP Logic and invoked from
 * Workshop widgets (buttons, action forms, AI chat panel).
 *
 * Each function receives context from the Workshop variables and returns
 * structured output rendered back into the UI.
 *
 * Function index:
 *   1. classifyTicket          – real-time triage of a new ticket description
 *   2. generateRootCauseReport – LLM narrative over a cluster's data
 *   3. suggestAutomationPlan   – ranked action plan for an opportunity
 *   4. summariseWeekForManager – Monday-morning digest for the IT manager
 *   5. answerAnalystQuestion    – free-form AIP chat grounded in ticket data
 */

import {
  AipFunctions,
  FunctionContext,
  ObjectSet,
} from "@palantir/aip-logic";

// ---------------------------------------------------------------------------
// Shared types
// ---------------------------------------------------------------------------

interface TicketCluster {
  subcategory: string;
  department: string;
  ticket_count: number;
  avg_resolution_hours: number;
  sla_breach_rate: number;
  avg_satisfaction: number;
  automability_score: number;
  affected_departments: string[];
}

interface AutomationOpportunity {
  rank: number;
  subcategory: string;
  recommended_automation: string;
  implementation_effort: "Quick Win" | "Medium Effort" | "Long Term";
  estimated_annual_hours_saved: number;
  projected_annual_tickets: number;
  departments_affected: number;
}

// ---------------------------------------------------------------------------
// 1. classifyTicket
// ---------------------------------------------------------------------------
/**
 * Real-time triage when a new ticket is submitted.
 * Returns: predicted category, subcategory, suggested priority, and
 * a one-sentence guidance note for the submitter.
 *
 * Called by: Workshop "Submit Ticket" action form
 */
export async function classifyTicket(
  ctx: FunctionContext,
  description: string,
  submitterDepartment: string
): Promise<{
  predicted_category: string;
  predicted_subcategory: string;
  suggested_priority: string;
  triage_note: string;
  estimated_resolution_hours: number;
}> {
  const prompt = `
You are an expert IT helpdesk analyst for a large performing-arts organisation.
Classify the following support ticket into one of these categories:

Categories:
- Account & Access > Password Reset
- Account & Access > VPN / Remote Access
- Network & Connectivity > WiFi Outage
- Network & Connectivity > Printer / Peripheral
- Software & Applications > Ticketing System
- Software & Applications > Office / Productivity
- Hardware > Laptop / Desktop
- Hardware > Audio / Visual
- Security > Phishing / Suspicious Email
- Onboarding > New Hire Setup

Submitter department: ${submitterDepartment}
Ticket description: "${description}"

Respond ONLY with a valid JSON object with these fields:
{
  "predicted_category": string,
  "predicted_subcategory": string,
  "suggested_priority": "Low" | "Medium" | "High" | "Critical",
  "triage_note": string (one sentence for the submitter explaining next steps),
  "estimated_resolution_hours": number
}
`.trim();

  const response = await ctx.claude.complete({ prompt, maxTokens: 300 });

  try {
    return JSON.parse(response.text);
  } catch {
    // Fallback if model returns non-JSON
    return {
      predicted_category: "Uncategorised",
      predicted_subcategory: "Uncategorised",
      suggested_priority: "Medium",
      triage_note: "Your ticket has been received and will be reviewed shortly.",
      estimated_resolution_hours: 24,
    };
  }
}

// ---------------------------------------------------------------------------
// 2. generateRootCauseReport
// ---------------------------------------------------------------------------
/**
 * Generates a plain-English root-cause narrative for a selected cluster.
 * The IT manager clicks a cluster in the dashboard and gets a 3-paragraph
 * analysis they can act on immediately.
 *
 * Called by: Workshop "Analyse Cluster" button
 */
export async function generateRootCauseReport(
  ctx: FunctionContext,
  cluster: TicketCluster,
  recentTicketDescriptions: string[]   // up to 10 representative descriptions
): Promise<{
  headline: string;
  root_cause_analysis: string;
  immediate_actions: string[];
  longer_term_recommendation: string;
  confidence: "High" | "Medium" | "Low";
}> {
  const sampleDescriptions = recentTicketDescriptions.slice(0, 10).join("\n- ");

  const prompt = `
You are a senior IT systems analyst. Analyse the following ticket cluster data
and provide a concise root-cause assessment.

Cluster details:
  - Issue type:             ${cluster.subcategory}
  - Department:             ${cluster.department}
  - Total tickets:          ${cluster.ticket_count}
  - Avg resolution (hrs):   ${cluster.avg_resolution_hours.toFixed(1)}
  - SLA breach rate:        ${(cluster.sla_breach_rate * 100).toFixed(1)}%
  - Avg satisfaction:       ${cluster.avg_satisfaction?.toFixed(1) ?? "N/A"} / 5
  - Automability score:     ${cluster.automability_score} / 100

Representative ticket descriptions:
- ${sampleDescriptions}

Produce a JSON object:
{
  "headline": string (≤ 15 words, the key finding),
  "root_cause_analysis": string (2–3 sentences identifying WHY this is happening),
  "immediate_actions": string[] (3–5 bullet actions the IT team can take this week),
  "longer_term_recommendation": string (1–2 sentences on a permanent fix),
  "confidence": "High" | "Medium" | "Low"
}
`.trim();

  const response = await ctx.claude.complete({ prompt, maxTokens: 600 });

  try {
    return JSON.parse(response.text);
  } catch {
    return {
      headline: `Elevated ${cluster.subcategory} tickets in ${cluster.department}`,
      root_cause_analysis:
        "Unable to generate analysis. Please review the ticket descriptions manually.",
      immediate_actions: ["Manually review ticket sample", "Escalate to IT lead"],
      longer_term_recommendation: "Conduct root-cause workshop with affected department.",
      confidence: "Low",
    };
  }
}

// ---------------------------------------------------------------------------
// 3. suggestAutomationPlan
// ---------------------------------------------------------------------------
/**
 * Given a ranked automation opportunity, produces a detailed, actionable
 * implementation plan the IT team can use as a project brief.
 *
 * Called by: Workshop "Generate Automation Plan" button on the
 * Automation Opportunities table.
 */
export async function suggestAutomationPlan(
  ctx: FunctionContext,
  opportunity: AutomationOpportunity
): Promise<{
  project_title: string;
  executive_summary: string;
  implementation_steps: Array<{ step: number; title: string; detail: string; owner: string }>;
  tools_recommended: string[];
  estimated_roi_statement: string;
  risks: string[];
}> {
  const prompt = `
You are an IT automation architect. Draft an implementation plan for the
following automation opportunity.

Opportunity:
  - Issue type:                 ${opportunity.subcategory}
  - Recommended automation:     ${opportunity.recommended_automation}
  - Implementation effort tier: ${opportunity.implementation_effort}
  - Projected annual tickets:   ${opportunity.projected_annual_tickets}
  - Estimated hours saved/yr:   ${opportunity.estimated_annual_hours_saved}
  - Departments affected:       ${opportunity.departments_affected}

Respond with a JSON object:
{
  "project_title": string,
  "executive_summary": string (2 sentences, written for a non-technical manager),
  "implementation_steps": [
    { "step": 1, "title": string, "detail": string, "owner": string }
  ],
  "tools_recommended": string[],
  "estimated_roi_statement": string (1 sentence with the numbers),
  "risks": string[]
}
`.trim();

  const response = await ctx.claude.complete({ prompt, maxTokens: 800 });

  try {
    return JSON.parse(response.text);
  } catch {
    return {
      project_title: `Automate ${opportunity.subcategory}`,
      executive_summary: "See recommended_automation field for high-level approach.",
      implementation_steps: [],
      tools_recommended: [],
      estimated_roi_statement: `Estimated ${opportunity.estimated_annual_hours_saved} agent-hours saved per year.`,
      risks: ["Plan generation failed — review manually."],
    };
  }
}

// ---------------------------------------------------------------------------
// 4. summariseWeekForManager
// ---------------------------------------------------------------------------
/**
 * Monday-morning digest: summarises the prior week's ticket activity,
 * flags anomalies vs the rolling 4-week average, and highlights the
 * top action item for the IT lead.
 *
 * Called by: Workshop "Generate Weekly Brief" button (or a scheduled action)
 */
export async function summariseWeekForManager(
  ctx: FunctionContext,
  currentWeekStats: {
    total_tickets: number;
    sla_breach_rate: number;
    avg_resolution_hours: number;
    top_category: string;
    top_department: string;
    open_tickets: number;
    critical_tickets: number;
  },
  priorFourWeekAvg: {
    total_tickets: number;
    sla_breach_rate: number;
    avg_resolution_hours: number;
  }
): Promise<{
  subject_line: string;
  digest_html: string;
  top_action_item: string;
  sentiment: "Positive" | "Neutral" | "Attention Required";
}> {
  const ticketDelta = currentWeekStats.total_tickets - priorFourWeekAvg.total_tickets;
  const slaDelta    = currentWeekStats.sla_breach_rate - priorFourWeekAvg.sla_breach_rate;

  const prompt = `
You are writing a Monday IT operations brief for the IT Director.
Be direct and data-driven. Use HTML for the digest body (h3, ul, li, b tags only).

This week's numbers:
  - Total tickets:        ${currentWeekStats.total_tickets}  (4-week avg: ${priorFourWeekAvg.total_tickets}, delta: ${ticketDelta > 0 ? "+" : ""}${ticketDelta})
  - SLA breach rate:      ${(currentWeekStats.sla_breach_rate * 100).toFixed(1)}%  (avg: ${(priorFourWeekAvg.sla_breach_rate * 100).toFixed(1)}%)
  - Avg resolution (hrs): ${currentWeekStats.avg_resolution_hours.toFixed(1)}  (avg: ${priorFourWeekAvg.avg_resolution_hours.toFixed(1)})
  - Top issue category:   ${currentWeekStats.top_category}
  - Most affected dept:   ${currentWeekStats.top_department}
  - Currently open:       ${currentWeekStats.open_tickets}
  - Critical open:        ${currentWeekStats.critical_tickets}

Respond with JSON:
{
  "subject_line": string,
  "digest_html": string,
  "top_action_item": string (one sentence, imperative),
  "sentiment": "Positive" | "Neutral" | "Attention Required"
}
`.trim();

  const response = await ctx.claude.complete({ prompt, maxTokens: 700 });

  try {
    return JSON.parse(response.text);
  } catch {
    return {
      subject_line: "Weekly IT Operations Brief",
      digest_html: "<p>Digest generation failed. Please review dashboard manually.</p>",
      top_action_item: "Review open critical tickets immediately.",
      sentiment: "Neutral",
    };
  }
}

// ---------------------------------------------------------------------------
// 5. answerAnalystQuestion
// ---------------------------------------------------------------------------
/**
 * Free-form AIP chat panel grounded in the live ticket data context.
 * The analyst can ask questions like "Why did WiFi tickets spike in March?"
 * and get a grounded, data-aware response.
 *
 * Called by: Workshop AIP Chat widget
 */
export async function answerAnalystQuestion(
  ctx: FunctionContext,
  question: string,
  dataContext: {
    total_tickets: number;
    date_range: string;
    top_categories: Array<{ subcategory: string; count: number; pct: number }>;
    top_departments: Array<{ department: string; count: number }>;
    overall_sla_breach_rate: number;
    avg_resolution_hours: number;
  }
): Promise<{ answer: string; data_caveats: string | null }> {
  const categoryList = dataContext.top_categories
    .map((c) => `${c.subcategory}: ${c.count} (${c.pct.toFixed(1)}%)`)
    .join(", ");

  const deptList = dataContext.top_departments
    .map((d) => `${d.department}: ${d.count}`)
    .join(", ");

  const prompt = `
You are an IT analytics assistant with access to the following aggregated ticket data.
Answer the analyst's question concisely and accurately. If the data doesn't support a
definitive answer, say so.

Data context (${dataContext.date_range}, ${dataContext.total_tickets} total tickets):
  - Top issue categories: ${categoryList}
  - Most affected departments: ${deptList}
  - Overall SLA breach rate: ${(dataContext.overall_sla_breach_rate * 100).toFixed(1)}%
  - Average resolution time: ${dataContext.avg_resolution_hours.toFixed(1)} hours

Analyst question: "${question}"

Respond with JSON:
{
  "answer": string (2–4 sentences, plain English),
  "data_caveats": string | null (note any data limitations relevant to the answer)
}
`.trim();

  const response = await ctx.claude.complete({ prompt, maxTokens: 400 });

  try {
    return JSON.parse(response.text);
  } catch {
    return {
      answer: "I was unable to process that question. Please rephrase or check the data context.",
      data_caveats: null,
    };
  }
}
