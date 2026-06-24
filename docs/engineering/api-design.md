# API Design — She'll Be Hired

_Owner: Engineering · REST/JSON over HTTPS · Base path: `/api/v1` · Auth: Bearer JWT_

Conventions: UUIDs for ids; ISO-8601 timestamps; `snake_case` JSON; cursor or
page/limit pagination; errors as `{ "error": { "code", "message", "details?" } }`.
Long-running work returns `202 Accepted` with a `job`/`status` to poll or stream.
The live, authoritative contract is the OpenAPI schema FastAPI serves at
`/docs` and `/openapi.json`.

---

## Auth
| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/auth/register` | Create account (email, password). |
| `POST` | `/auth/login` | → `{access_token, refresh_token}`. |
| `POST` | `/auth/refresh` | Rotate refresh → new access token. |
| `POST` | `/auth/logout` | Revoke refresh token. |
| `GET`  | `/auth/me` | Current user + profile. |

## Profile & résumé intake
| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/resumes` | Upload résumé (multipart). → `202`, enqueues parse. |
| `GET`  | `/resumes/{id}` | Parse status + extracted draft. |
| `GET`  | `/profile` | Full structured knowledge base. |
| `PATCH`| `/profile` | Edit top-level profile (name, links, location…). |

## Career knowledge base (evidence)
Generic CRUD per evidence type; confirmation is what makes a fact usable.
| Method | Path | Purpose |
|--------|------|---------|
| `GET/POST` | `/experiences` | List / add work experience. |
| `GET/PATCH/DELETE` | `/experiences/{id}` | Manage a role. |
| `POST` | `/experiences/{id}/tasks` | Add a task. |
| `POST` | `/experiences/{id}/achievements` | Add an achievement (+ metrics). |
| `GET/POST` | `/skills`,`/education`,`/projects`,`/certifications`,`/volunteering`,`/research`,`/extracurriculars` | Same shape per type. |
| `POST` | `/evidence/{type}/{id}/confirm` | Mark `verified` (triggers embedding). |
| `POST` | `/evidence/{type}/{id}/reject` | Mark `rejected`. |

## Guided onboarding (Profile Builder)
| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/onboarding/start` | Begin questionnaire → `chat_session` + first question batch. |
| `POST` | `/onboarding/{session_id}/answer` | Submit answers → next batch (or done). |
| `GET`  | `/onboarding/{session_id}` | Resume an in-progress questionnaire. |

## Job descriptions
| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/job-descriptions` | Paste text or upload ad → `202`, enqueues analysis. |
| `GET`  | `/job-descriptions/{id}` | Analysis result (structured). |
| `GET`  | `/job-descriptions` | List the user's analysed jobs. |

## Matching (inspectable)
| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/job-descriptions/{id}/match` | Run/return ranked evidence + scores. |

## Generation
| Method | Path | Purpose |
|--------|------|---------|
| `GET`  | `/templates` | Available LaTeX templates (key, name, category, preview). |
| `POST` | `/generations` | Body: `{job_description_id, template_key, output_types[], target_length?}`. Reserves a credit, enqueues the pipeline → `202`. |
| `GET`  | `/generations/{id}` | Status, ATS score, strategy, version, PDF link. |
| `GET`  | `/generations/{id}/pdf` | Presigned download for the current version. |
| `GET`  | `/generations` | History for the user. |

## Conversational editing
| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/generations/{id}/chat` | Send an edit instruction → applies patch, re-renders, returns new version. May respond asking to save new info. |
| `POST` | `/generations/{id}/chat/save-evidence` | Confirm saving newly-introduced info to the knowledge base. |
| `GET`  | `/generations/{id}/versions` | Version history. |
| `POST` | `/generations/{id}/versions/{v}/restore` | Restore a prior version. |

## Payments & credits
| Method | Path | Purpose |
|--------|------|---------|
| `GET`  | `/billing/credits` | Current balance + allowance + reset date. |
| `POST` | `/billing/checkout/subscription` | Stripe Checkout session for Pro. |
| `POST` | `/billing/checkout/credits` | Stripe Checkout for a credit pack. |
| `POST` | `/billing/portal` | Stripe customer portal link. |
| `POST` | `/webhooks/stripe` | Stripe events (signed). Idempotent credit grants. |

## Account & privacy
| Method | Path | Purpose |
|--------|------|---------|
| `GET`  | `/account/export` | Enqueue a full data export (GDPR/APP access). |
| `DELETE` | `/account` | Permanently delete account + all data + stored files. |

## System
| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/health` | Liveness. |
| `GET` | `/ready` | Readiness (DB + Redis reachable). |

---

### Credit semantics (matches FR-PAY)
A credit is **reserved** when a generation is enqueued and **committed** only when
the pipeline succeeds and a PDF exists. Failures release the reservation, so a
broken render never costs the user. Reservation + commit are transactional.

### Async pattern
`202` responses include `{ "id", "status": "queued|processing|done|failed" }`.
Clients poll `GET /{resource}/{id}` or subscribe to the SSE stream
(`/generations/{id}/events`) for live progress through the pipeline stages.
