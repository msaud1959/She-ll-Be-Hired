# Product Requirements Document — She'll Be Hired

_Owner: Product · Last updated: 2026-06-24 · Status: MVP_

---

## 1. Vision

Give every job seeker a tireless, honest career agent that knows their real history and writes the strongest possible *truthful* application for any specific job in minutes.

## 2. Non-negotiable principles

1. **Never fabricate.** No invented experience, no invented metrics. Enforced architecturally, not just in prompts.
2. **Structured DB is the source of truth.** Vectors are an index over it, never the canonical store.
3. **Relevance over completeness.** A targeted résumé beats a complete one. The agent selects and prioritises.
4. **ATS-readiness, honestly framed.** Optimise for clean, parseable structure; score internally; never promise a third-party ATS pass.
5. **The user owns and confirms their data.** Extracted/inferred facts require user confirmation before becoming "verified evidence."

## 3. Personas

- **Grace, 23, new graduate (AU).** Applying to 80 grad roles. Thin experience; needs help surfacing projects, volunteering, and extracurriculars as real evidence. Time-poor, low typing tolerance.
- **Sam, 31, career switcher.** Six roles across two industries. Needs the agent to *cut* irrelevant history and reframe transferable skills per job.
- **Priya, 38, senior IC/manager.** Strong but sprawling history. Needs concise, metric-led, seniority-appropriate tailoring and a matching cover letter + LinkedIn refresh.

## 4. Core user flow (MVP)

```
Sign up → Upload résumé → Confirm extracted profile → 10-min guided Q&A
   → Verified Career Knowledge Base
        → Paste job description → JD analysis
            → Matching & strategy (ranked evidence + plan)
                → Pick template → Generate résumé + cover letter (LaTeX→PDF)
                    → Chat edits ("shorter", "more BA keywords", "one page")
                        → Download / export
```

Detailed step requirements correspond 1:1 to the founding spec (Steps 1–10). The mapping and acceptance criteria live in [§6](#6-functional-requirements--acceptance-criteria).

## 5. Scope

### In scope (MVP)
User signup/login · résumé upload (PDF/DOCX/TXT) · résumé parsing → structured profile · AI follow-up questionnaire (chat) · verified career profile storage (structured + vector) · job-description input & analysis · job-to-profile matching & strategy · résumé generation with 2–3 LaTeX templates · cover-letter generation · PDF export · chat-based editing · basic payment/credit system.

### Deferred (post-MVP — see roadmap)
Voice questionnaire · LinkedIn optimisation surface · recruiter-message UI · job-tracking dashboard · Chrome extension · company-research cover letters · interview prep · analytics. (Several have backend scaffolding so they are cheap to surface later.)

## 6. Functional requirements & acceptance criteria

> ID format: `FR-<area>-<n>`. Each maps to a spec step.

### FR-AUTH — Accounts (spec Step 1)
- **FR-AUTH-1** Users can register with email + password; passwords hashed (argon2/bcrypt). _AC: weak passwords rejected; duplicate email rejected; login returns a JWT access + refresh token._
- **FR-AUTH-2** Authenticated sessions via short-lived access token + refresh token rotation.

### FR-PARSE — Résumé upload & parsing (spec Step 1)
- **FR-PARSE-1** Accept PDF, DOCX, TXT up to 10 MB. _AC: oversized/unsupported files rejected with a clear error._
- **FR-PARSE-2** Extract: name, contact, location, links (LinkedIn/portfolio/GitHub), education, work experience, skills, projects, certifications, volunteering, research, extracurriculars, achievements. _AC: extracted draft is returned for review; nothing is marked "verified" yet._
- **FR-PARSE-3** Parsing runs as a background job; the UI shows progress and the editable result.

### FR-PROFILE — Guided expansion & knowledge base (spec Steps 2–3)
- **FR-PROFILE-1** After extraction, the Profile Builder Agent asks role-aware follow-up questions (multiple-choice, short-answer, metric, yes/no, clarification). _AC: a Business Analyst gets BA-style questions; a Developer gets dev-style questions._
- **FR-PROFILE-2** First-time onboarding is designed to complete in ~10 minutes; questions are prioritised by expected résumé value.
- **FR-PROFILE-3** User confirms each fact; only confirmed facts become **verified evidence**. _AC: unconfirmed AI inferences are visibly flagged and excluded from generation._
- **FR-PROFILE-4** Data is stored in the structured DB (source of truth) **and** embedded into pgvector for retrieval.

### FR-JD — Job description analysis (spec Step 4)
- **FR-JD-1** User pastes text or uploads a job ad. The JD Analyzer extracts: title, required skills, preferred skills, responsibilities, keywords, tools/tech, industry/domain, seniority, soft skills, selection criteria, ATS keywords. _AC: output is structured JSON persisted to `job_descriptions`._

### FR-MATCH — Matching & strategy (spec Step 5)
- **FR-MATCH-1** For a given JD, retrieve and **rank** the most relevant roles, tasks, achievements, skills, projects from the knowledge base (vector + structured signals). _AC: ranking is reproducible and inspectable._
- **FR-MATCH-2** Produce a **résumé strategy**: which roles to feature/shorten/cut, which projects/skills to include, which keywords to weave in — *before* writing. _AC: strategy is persisted and shown to the user/agent as the plan._

### FR-GEN — Generation (spec Steps 6–8)
- **FR-GEN-1** Generate résumé sections (summary, targeted skills, experience bullets, education, projects, certifications, optional volunteering/research) using **only** selected verified evidence. _AC: every generated bullet references ≥1 evidence ID; the validator rejects unsupported numeric claims._
- **FR-GEN-2** Render via a chosen LaTeX template to PDF. _AC: ≥2 templates available; user previews and selects before generating; PDF exports cleanly._
- **FR-GEN-3** Generate a tailored, human-sounding cover letter (opening, interest, evidence, fit, confident close).
- **FR-GEN-4** Generate LinkedIn About + headline, short bio, career objective, job-specific summary, recruiter message, email application message (backend ready; surfaced per roadmap).

### FR-ATS — ATS compatibility (spec Step 6)
- **FR-ATS-1** Run an internal ATS-readiness check on structure, headings, keyword coverage, parseability, readability; return a 0–100 score + actionable fixes. _AC: copy never guarantees an external ATS pass; target internal score ≥90._

### FR-CHAT — Conversational editing (spec Step 9)
- **FR-CHAT-1** Users issue edit instructions ("make it one page", "add Power BI", "remove this job", "use another template"); the system updates the document and re-renders. _AC: each edit produces a new `document_version`; prior versions are retrievable._
- **FR-CHAT-2** When an edit introduces new factual info, the system asks whether to save it to the knowledge base; it is only saved on confirmation.

### FR-PAY — Payments & credits (spec Step 10)
- **FR-PAY-1** PAYG per-generation purchase and A$20/mo subscription (50 credits) via Stripe. _AC: credits decrement on successful generation; generation is blocked at zero credits with an upsell._
- **FR-PAY-2** Webhooks reconcile subscription state and credit grants idempotently.

## 7. Non-functional requirements

- **Performance**: JD-analysis < 8 s p95; full résumé+render < 30 s p95 (async with progress).
- **Reliability**: generation pipeline is resumable; a failed render never consumes a credit.
- **Privacy/security**: see [security-privacy.md](../engineering/security-privacy.md). Encryption in transit + at rest; AU data residency; export & delete.
- **Accessibility**: WCAG 2.1 AA target for the web client.
- **Observability**: structured logs, request tracing, per-agent token/cost metering.

## 8. Success metrics

- Activation: % of signups that complete the knowledge base.
- Aha: % of knowledge-base builders who generate ≥1 application.
- Quality: internal ATS score distribution; edit-rate per document (proxy for first-pass quality).
- Trust: 0 substantiated reports of fabricated content.
- Business: free→paid conversion; ARPU; COGS/generation.

## 9. Open questions

- Voice questionnaire: native browser speech vs. provider STT? (deferred; see roadmap)
- Multi-page vs. strict one-page default by persona/region.
- How aggressively to auto-confirm low-risk extracted facts to cut onboarding time without violating the "user confirms" principle.
