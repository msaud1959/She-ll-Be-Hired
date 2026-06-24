# She'll Be Hired — Business Plan

_Owner: CEO · Last updated: 2026-06-24 · Status: Living document_

---

## 1. The one-line thesis

Job seekers waste hours hand-tailoring résumés for every application and still get filtered out by ATS keyword screens. **She'll Be Hired** captures a person's real career history once, then generates a *targeted, evidence-based, ATS-friendly* résumé and cover letter for each specific job in under two minutes — without fabricating anything.

## 2. Problem

- A serious job search means **50–150 applications**. Tailoring each one properly takes 30–60 minutes; most people give up and send a generic résumé.
- **75%+ of mid-to-large employers use an ATS** that ranks résumés on keyword and structure matching. Generic résumés get filtered before a human sees them.
- Existing AI résumé tools optimise for *speed* and produce generic, obviously-AI text that (a) reuses the same content for every job and (b) hallucinates achievements, which is professionally dangerous.
- The painful work isn't *formatting* — it's **deciding what to include**: which of my six jobs, which bullets, which numbers, which keywords, for *this* role.

## 3. Solution & the wedge

A career-application **agent** with three layers of moat:

1. **Verified Career Knowledge Base** — a structured, user-confirmed record of every role, task, achievement, metric, tool, and skill. Built once in ~10 minutes via guided AI questioning. This is the asset users won't want to rebuild elsewhere → **retention + switching cost**.
2. **Matching & ranking engine** — given a job description, semantically retrieve and *rank* the most relevant evidence, then decide a résumé strategy (what to include, shorten, or cut).
3. **Evidence-grounded generation** — every bullet traces back to a confirmed evidence record. The system **cannot** invent a metric it wasn't given. This is the trust differentiator competitors can't easily copy because it's architectural, not a prompt.

The wedge: **"Paste a job ad → get a tailored application in 2 minutes that you'd actually send."**

## 4. Market

- **TAM**: Global online recruitment + career tools. Hundreds of millions of active job seekers annually.
- **SAM (initial)**: English-speaking knowledge workers actively applying (AU, NZ, UK, then US/Canada). The spec's reference to *Seek* anchors an **Australia-first launch** — a concentrated, high-ATS, English market where we can dominate a beachhead before broadening.
- **SOM (Year 1)**: Low-five-figures of paying users via organic + content + a Chrome extension on Seek/LinkedIn/Indeed.

## 5. Business model

Hybrid, matching the spec:

| Plan | Price | What you get |
|------|-------|--------------|
| **Pay-as-you-go** | A$2 / generation | One output (résumé *or* cover letter *or* LinkedIn pack). No commitment. |
| **Pro (monthly)** | A$20 / month | 50 generation credits / month, all output types, version history, priority rendering. |
| **Free trial** | A$0 | Build the knowledge base + 3 generations, so the value is felt before paying. |

A "generation" = one rendered output. A tailored application (résumé + cover letter) = 2 credits. 50 credits ≈ 25 full applications/month, comfortably more than an active seeker needs.

**Why this works:** the free tier front-loads the 10-minute knowledge-base build (the sunk-cost / aha moment). The marginal cost per generation is small (see unit economics) so PAYG is profitable and the subscription is high-margin.

## 6. Unit economics (per generation, target at scale)

| Cost line | Estimate (A$) | Note |
|-----------|---------------|------|
| LLM tokens (strategy + writing agents) | 0.05–0.20 | Routed: cheap model for utility steps, premium only for final writing. Prompt caching on the static knowledge base. |
| Embeddings | <0.01 | Embedded once on profile build, reused. |
| LaTeX render (compute) | <0.01 | Tectonic, seconds of CPU. |
| Storage + bandwidth | <0.01 | PDFs are small. |
| **Total COGS / generation** | **≈ A$0.10–0.25** | |
| **Price / generation** | **A$2 PAYG / ~A$0.80 effective on Pro** | |

Gross margin target: **80%+**. The lever is model routing + prompt caching, detailed in [ADR-0005](../decisions/0005-ai-model-strategy.md).

## 7. Go-to-market

1. **Beachhead**: Australian grads + early-career switchers (the cohort that applies most and tailors least). Channels: university career centres, r/auscareers, LinkedIn content, TikTok "apply with me" content.
2. **Product-led growth**: free knowledge-base build + 3 generations; the rendered PDF carries a subtle "Made with She'll Be Hired" footer on free tier only.
3. **Chrome extension** (fast-follow): one-click "tailor for this ad" on Seek / LinkedIn / Indeed — distribution where the intent already is.
4. **Content/SEO**: "ATS-friendly résumé for <role>" landing pages, each demonstrating the tailoring engine.

## 8. Competitive landscape

| Competitor type | Weakness we exploit |
|-----------------|---------------------|
| Generic AI résumé builders (Rezi, Kickresume, Teal) | One résumé reused everywhere; weak per-job tailoring; hallucination risk. |
| LLM chat (ChatGPT/Gemini) | No persistent verified profile; users re-paste their history every time; no ATS LaTeX rendering; no evidence guardrails. |
| Human résumé writers | Slow, expensive (A$150–500), don't scale to 100 applications. |

Our moat = the **knowledge base** (data network effect per user) + **evidence-grounded matching** (trust) + **ATS LaTeX rendering** (output quality).

## 9. Key risks & mitigations

| Risk | Mitigation |
|------|------------|
| **LLM hallucinates achievements** → reputational + user harm | Evidence-provenance architecture ([ADR-0007](../decisions/0007-evidence-provenance-and-anti-fabrication.md)): generation can only use confirmed evidence IDs; an output validator rejects unsupported claims. |
| **"ATS score" over-promising** | We score on *our* internal rubric and explicitly never guarantee third-party ATS scores (matches the spec's caution). Framed as "ATS-readiness", not a guaranteed pass. |
| **AI model cost spikes** | Provider-abstracted LLM client + model routing + caching; can switch/downgrade models per task. |
| **Privacy of sensitive career data** | Encryption at rest + in transit, data-minimisation, regional storage (AU), user-initiated export & delete. See [security-privacy.md](../engineering/security-privacy.md). |
| **Platform ToS (LinkedIn/Seek scraping)** | We never scrape; users paste/upload job ads themselves. The extension reads the page the user is already viewing, client-side. |

## 10. 18-month objectives (OKRs)

- **O1 — Prove the core loop.** KR: 1,000 knowledge bases built; ≥40% of users who build one generate ≥1 tailored application; ≥25% week-4 retention.
- **O2 — Convert.** KR: ≥6% free→paid conversion; A$20 ARPU on Pro; <A$0.30 COGS/generation.
- **O3 — Distribute.** KR: ship the Chrome extension; ≥30% of generations originate from it.

See [`../ROADMAP.md`](../ROADMAP.md) for how engineering milestones map to these.
