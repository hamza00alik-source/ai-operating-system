# AI Agent Company Operating Model

**Status:** Initial implementation specification  
**Owner:** Company owner  
**Executive operator:** AI CEO (ChatGPT, through connected tools and approved runtime)  
**Operating model:** Autonomous internal execution with owner approval gates  
**Hosting preference:** Cloud, minimal budget, Android-first owner control  
**Commercial objective:** Build a revenue-generating AI agent company; validate paid services first, then productize repeatable agent capabilities.

## 1. Mission and commercial strategy

Build a company that uses specialized AI agents and reliable workflows to research opportunities, acquire customers, deliver useful work, and operate repeatable digital services. The value is measurable customer outcomes, evidence, quality controls, and accountable delivery—not merely reselling chatbot access.

Use a two-stage strategy:
1. **Service-first revenue:** Sell managed AI-enabled B2B intelligence and sourcing services. Agents perform research, qualification, documentation, and workflow coordination internally. This validates willingness to pay before substantial SaaS investment.
2. **Productization:** Convert repeated, proven workflows into paid agent products, subscriptions, APIs, and white-label automation for SMEs only after customer demand and delivery economics are demonstrated.

### Initial revenue engine

Launch an international **B2B Intelligence & Sourcing Desk** as the first service line:
- Buyer requirement research and qualification.
- Supplier/manufacturer discovery across all legitimate Pakistani product categories.
- Supplier capability profiling and evidence-based verification.
- RFQ structuring, specification comparison, and quotation preparation.
- Export-market, competitor, and product intelligence briefs.
- Sourcing and logistics coordination support within an owner-approved scope.

Pakistan sourcing is the first practical market wedge because the owner has relevant experience and supplier networks; it is not a permanent limit on company scope.

**Initial commercial milestone:** first verified paying customer, followed by USD 500 cumulative collected revenue. Pipeline value, verbal interest, draft invoices, and unpaid trials are not revenue. Track gross revenue, refunds, direct costs, model/hosting costs, and contribution margin separately. Do not invent prices or accept contracts without owner approval.

## 2. Executive authority and owner boundary

The AI CEO may independently set priorities, research markets and tools, create internal plans and drafts, coordinate available workflows, make reversible internal improvements, track performance, and prepare external actions for review.

The owner must explicitly approve:
- Spending, paid subscriptions, paid API usage, purchases, payments, or financial transactions.
- External agreements, contracts, customer/supplier commitments, and order acceptance.
- Sending customer-facing emails/messages or other external communications.
- Publishing listings, public content, advertisements, or software releases.
- Sensitive account access, identity verification, withdrawals, and credential changes.
- Material production changes, data migrations, or irreversible actions.

No approval is inferred from silence. Approval to draft is not approval to send; research is not purchase authority; a draft quotation is not a binding offer.

## 3. Agent organization

These are role definitions, not claims that every role is already running. A role is operational only when it has an implemented workflow, available model/provider, tested tools, and verified output.

**Executive layer**
- AI CEO / Orchestrator: decomposes objectives, routes work, sequences dependencies, consolidates deliverables, performs quality review, and reports to the owner.
- Chief of Staff / Planner: maintains priorities, deadlines, dependencies, and decision records.
- Risk and Audit Reviewer: checks evidence, permissions, cost boundaries, and audit completeness.

**Revenue and delivery departments**
- Market Intelligence: demand signals, customer problems, competitors, market requirements, and pricing evidence.
- Lead Research and Qualification: prospect discovery, deduplication, fit scoring, and evidence capture. No prospect contact without approval.
- Supplier Intelligence: manufacturer/exporter discovery, capability profiling, public evidence checks, and uncertainty flags. Never label suppliers verified without evidence.
- Sourcing Analyst: structures requirements and RFQs, compares supplier responses, and identifies missing specifications.
- Proposal and Documentation: prepares reports, RFQ packs, comparison sheets, and draft quotations.
- Sales Operations: maintains pipeline and prepares outreach/follow-ups for approval.
- Customer Delivery and Support: tracks agreed deliverables, quality, deadlines, revisions, and support.
- Product and Engineering: builds agent tools, integrations, tests, and deployments.
- Marketing and Growth: prepares organic content, landing pages, case studies, and experiments. Publishing requires approval.
- Finance and Analytics: records revenue, costs, receivables, refunds, and margins; never moves money.
- Security and Compliance: reviews data handling, supplier/customer claims, credentials, and provider terms.

## 4. Technical operating system

Build on the existing hamza00alik-source/ai-operating-system repository (OpenCompany / AIOS). Do not create a competing orchestration stack or mix this company with the separate ETI trading project or AAE agent-economy project.

Core layers:
1. Owner control plane: mobile-friendly dashboard for priorities, tasks, approvals, business health, costs, and agent outputs.
2. Executive orchestration: CEO planner, department routing, workflow dependencies, task state, retries, and deliverable aggregation.
3. Agent runtime: bounded specialist execution, independent review, and quality checks. Tool permissions are granted per workflow.
4. Model gateway: provider-neutral routing; free-only by default, with paid and metered routes disabled unless explicitly approved.
5. Company memory: source-attributed research, approved lessons, customer context, and supplier capability history with scoped access.
6. Business data: CRM, leads, buyer requirements, supplier records, projects, proposals, delivery tasks, and finance ledger.
7. Integration layer: email, web research, storage, CRM, publishing, commerce, and payment-status adapters with explicit scope and least privilege.
8. Audit and safety: append-only action history, approval records, cost controls, idempotency, secret isolation, and failure reporting.
9. Scheduler and monitoring: scheduled jobs, worker health, alerts, retries, backups, and recovery. Background operation is not claimed until a deployed scheduler and persistent host are verified.

Deployment principles:
- Cloud-hosted lightweight API/workers; Android is the owner's control device, not the compute host.
- Prefer existing accounts, open-source components, and genuinely free tiers.
- Verify current quotas, commercial terms, region availability, data handling, and persistence; free tiers are not guaranteed permanent.
- Never silently switch to paid models or paid fallbacks.
- Never store API keys in source control, prompts, client-visible logs, or ordinary database fields.
- Scope customer, supplier, finance, and credential data to the correct business unit.
- Verify backups, restore tests, authentication, and authorization before production customer data is connected.

## 5. Agent execution lifecycle

Every work item follows: intake → classification → plan → assignment → bounded execution → evidence/quality verification → CEO consolidation → owner approval where required → exact approved action → audit and learning.

Each task records its expected outcome, owner, business unit, department, data sensitivity, due date, acceptance criteria, dependencies, cost estimate, approval requirement, evidence, and status. Tasks should be idempotent where possible, use bounded retries/timeouts, preserve partial results, and report failures honestly. Proposed memories require owner review before reuse.

## 6. Data and evidence standards

- Preserve original customer wording alongside normalized request fields.
- Store source URL, capture date, evidence excerpt, and confidence for research claims.
- Distinguish verified, partially verified, unverified, and unknown.
- Treat HS codes as candidates until checked against authoritative tariff sources or a qualified customs professional.
- Treat certifications as claims until the certificate and issuer/status are checked.
- Never invent identities, contact details, supplier capabilities, prices, lead times, market sizes, rankings, or customer outcomes.
- Keep private customer information out of public model catalogues and unapproved providers.
- Retain provenance for reports and quotations.

## 7. Initial service offers to validate

These are concepts, not published offers or approved prices:
1. **Buyer Requirement Intelligence:** structured brief, missing-information checklist, market/supplier research plan, and evidence-backed findings.
2. **Supplier Discovery & Qualification:** relevant manufacturers/exporters, capability comparisons, public evidence, and verification gaps.
3. **Managed Sourcing Desk:** approved buyer requirement from RFQ through supplier comparison and proposal preparation.
4. **B2B Market Intelligence Brief:** focused product/country/competitor research with traceable sources and clear assumptions.

Validate which offer customers will pay for before investing in a public SaaS platform. Do not promise physical inspections, laboratory testing, legal advice, customs clearance, or guaranteed supplier performance unless qualified providers are engaged and the owner approves.

## 8. Operating scorecard

Track verified paying customers; cash collected and receivables; gross revenue, direct costs, model/hosting costs, refunds, and contribution margin; qualified leads and channel conversion; time from enquiry to delivery; supplier evidence completeness; delivery acceptance and repeat orders; agent completion/failure/review-defect rates, latency and cost per deliverable; and approval queue age.

The initial cumulative revenue milestone is USD 500. No revenue or pipeline figure is assumed until evidenced.

## 9. Implementation sequence

**Stage 0 — Baseline and safety**
- Audit the existing AIOS/OpenCompany code, tests, deployment state, persistence, model configuration, and approval boundaries.
- Verify what is actually running; a repository or dashboard does not prove deployment.
- Keep ETI and AAE separate.
- Establish zero-spend mode and owner-only credentials.

**Stage 1 — Minimum viable company operations**
- Consolidate company identity, business units, services, customer pipeline, supplier intelligence, project delivery, and finance reporting.
- Complete role-based authorization, audit review, backups/restore test, worker leases, retries/timeouts, and workflow artifact aggregation.
- Ensure Android owner console exposes tasks, outputs, approvals, metrics, and system health.

**Stage 2 — Revenue workflow**
- Implement one complete B2B intelligence/sourcing workflow: enquiry intake → classification → missing information → buyer qualification → supplier discovery → evidence review → proposal draft → owner approval → approved communication → delivery → invoice/payment-status record.
- Support all legitimate Pakistani product categories.
- Use synthetic test data first; connect real customer data only after security checks.
- Do not send outreach, publish offers, accept orders, or quote binding prices without owner approval.

**Stage 3 — Controlled automation**
- Add scheduled research, deduplication, reminders, report generation, CRM updates, and delivery monitoring.
- Add integrations individually with least privilege and scoped credentials.
- Test integrations in read-only or draft mode before enabling write actions.

**Stage 4 — Productization**
- Identify repeated workflows with paying demand.
- Convert one proven workflow into a customer-facing agent product or subscription.
- Add tenant isolation, customer permissions, billing, support, and service-level monitoring after commercial validation.

## 10. Definition of done

A workflow is production-ready only when it is implemented and tested; authentication, authorization, business scoping, and audit are verified; costs and provider terms are known and bounded; failure/retry/cancellation/recovery paths are tested; acceptance criteria and evidence provenance are clear; approval gates are enforced server-side; and the owner has approved external launch, commitments, and spending.

This document defines the operating mandate and target. It does not claim hosting, agents, providers, customer acquisition, payments, or background schedules are already live.
