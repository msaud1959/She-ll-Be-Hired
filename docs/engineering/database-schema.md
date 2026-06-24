# Database Schema — She'll Be Hired

_Owner: Engineering · Postgres 16 + pgvector · Last updated: 2026-06-24_

The structured tables are the **source of truth**. Embeddings live in `vector`
columns and are an *index over* this data, never a replacement for it
([ADR-0003](../decisions/0003-postgres-pgvector-over-dedicated-vector-db.md)).

The SQLAlchemy models implementing this schema are in
[`backend/app/models/`](../../backend/app/models/). All tables use UUID primary
keys, `created_at`/`updated_at` timestamps, and (where user-owned) a
`user_id` FK with `ON DELETE CASCADE` so account deletion removes all data.

---

## 1. Verification & provenance (cross-cutting)

Career-evidence tables carry two columns that power the anti-fabrication
guarantee ([ADR-0007](../decisions/0007-evidence-provenance-and-anti-fabrication.md)):

- `verification_status` — `unconfirmed` | `verified` | `rejected`. Only `verified`
  rows are eligible for generation.
- `source` — `resume_parse` | `user_questionnaire` | `user_manual` | `chat_edit`.
  Tells us where a fact came from for audit + UI badges.

## 2. Entity overview

```
users ──1:1── user_profiles
  │
  ├──1:N── resumes (uploaded files + parse status)
  ├──1:N── work_experiences ──1:N── experience_tasks
  │                          ├──1:N── achievements ──1:N── metrics
  │                          └──N:M── skills (via experience_skills)
  ├──1:N── education
  ├──1:N── projects
  ├──1:N── certifications
  ├──1:N── volunteering
  ├──1:N── research_experience
  ├──1:N── extracurricular_activities
  ├──1:N── skills
  │
  ├──1:N── job_descriptions (analysed target jobs)
  ├──1:N── generated_documents ──1:N── document_versions
  ├──1:N── chat_sessions ──1:N── chat_messages
  │
  ├──1:1── generation_credits
  ├──1:N── payments
  └──1:N── subscriptions

embeddings (polymorphic vector index over the evidence tables)
latex_templates (system-owned reference data)
```

## 3. Tables

### Identity & profile
| Table | Key columns | Notes |
|-------|-------------|-------|
| `users` | `id`, `email` (unique), `password_hash`, `is_active`, `is_verified` | Auth root. Argon2/bcrypt hash. |
| `user_profiles` | `user_id`, `full_name`, `headline`, `location`, `phone`, `links` (jsonb: linkedin/github/portfolio), `summary` | The person's top-level identity. |

### Résumé intake
| Table | Key columns | Notes |
|-------|-------------|-------|
| `resumes` | `user_id`, `storage_key`, `mime_type`, `parse_status`, `parsed_payload` (jsonb), `error` | The uploaded file + raw structured parse before it's split into evidence tables. |

### Career knowledge base (evidence)
| Table | Key columns | Notes |
|-------|-------------|-------|
| `work_experiences` | `user_id`, `role_title`, `company`, `location`, `start_date`, `end_date`, `is_current`, `industry`, `summary`, `verification_status`, `source` | One role. Mirrors the spec's per-experience fields. |
| `experience_tasks` | `work_experience_id`, `description`, `tools` (text[]), `verification_status`, `source` | Individual responsibilities/tasks under a role. |
| `achievements` | `user_id`, `work_experience_id?`, `project_id?`, `statement`, `verification_status`, `source` | Quantifiable wins. May attach to a role or a project. |
| `metrics` | `achievement_id`, `label`, `value`, `unit`, `direction` (increase/decrease) | Structured numbers behind an achievement — the *only* place numbers come from. |
| `skills` | `user_id`, `name`, `category` (technical/tool/soft/domain), `proficiency`, `verification_status`, `source` | De-duplicated skill list. |
| `experience_skills` | `work_experience_id`, `skill_id` | N:M link. |
| `education` | `user_id`, `institution`, `qualification`, `field`, `start_date`, `end_date`, `grade`, `verification_status`, `source` | |
| `projects` | `user_id`, `name`, `description`, `role`, `tools` (text[]), `link`, `verification_status`, `source` | |
| `certifications` | `user_id`, `name`, `issuer`, `issue_date`, `expiry_date`, `credential_id`, `verification_status`, `source` | |
| `volunteering` | `user_id`, `organisation`, `role`, `description`, `start_date`, `end_date`, `verification_status`, `source` | |
| `research_experience` | `user_id`, `title`, `institution`, `description`, `link`, `verification_status`, `source` | |
| `extracurricular_activities` | `user_id`, `title`, `description`, `verification_status`, `source` | |

### Targeting & generation
| Table | Key columns | Notes |
|-------|-------------|-------|
| `job_descriptions` | `user_id`, `raw_text`, `company`, `title`, `analysis` (jsonb: skills/keywords/tools/seniority/criteria/ats_keywords), `analysis_status` | Result of the JD Analyzer; cached for reuse. |
| `generated_documents` | `user_id`, `job_description_id`, `doc_type` (resume/cover_letter/linkedin/etc.), `template_id?`, `strategy` (jsonb), `ats_score`, `current_version_id`, `status`, `storage_key_pdf` | A generated artifact for a (user, job) pair. |
| `document_versions` | `generated_document_id`, `version_no`, `content` (jsonb: structured sections), `latex_source`, `storage_key_pdf`, `created_by` (system/chat_edit), `change_summary` | Immutable version history; every chat edit appends one. |
| `latex_templates` | `id`, `key`, `name`, `category`, `description`, `engine`, `file_path`, `is_active` | System-owned. Seeded from `backend/latex_templates/`. |

### Conversational layer
| Table | Key columns | Notes |
|-------|-------------|-------|
| `chat_sessions` | `user_id`, `kind` (onboarding/editing), `generated_document_id?`, `state` (jsonb) | A questionnaire run or an editing conversation. |
| `chat_messages` | `chat_session_id`, `role` (user/assistant/system), `content`, `payload` (jsonb: structured questions/answers), `tokens` | |

### Vector index
| Table | Key columns | Notes |
|-------|-------------|-------|
| `embeddings` | `user_id`, `owner_type` (work_experience/task/achievement/project/skill/...), `owner_id`, `content` (the embedded text), `embedding` (`vector(N)`), `model`, `dims` | Polymorphic. Joined back to the canonical row by (`owner_type`,`owner_id`). **HNSW** index on `embedding` for cosine search, partial-indexed per `user_id`. |

### Billing
| Table | Key columns | Notes |
|-------|-------------|-------|
| `generation_credits` | `user_id` (unique), `balance`, `monthly_allowance`, `period_resets_at` | Current credit wallet. |
| `subscriptions` | `user_id`, `stripe_subscription_id`, `status`, `plan`, `current_period_end` | |
| `payments` | `user_id`, `stripe_payment_intent_id`, `amount`, `currency`, `kind` (subscription/credit_pack), `status`, `credits_granted` | Idempotent record per Stripe event. |

## 4. Key indexes

- `embeddings`: HNSW on `embedding` (`vector_cosine_ops`), btree on (`user_id`, `owner_type`).
- `work_experiences`, `skills`, etc.: btree on (`user_id`, `verification_status`).
- `job_descriptions`: btree on `user_id`; `generated_documents`: btree on (`user_id`, `job_description_id`).
- `payments.stripe_payment_intent_id` unique (idempotency).

## 5. Retention & deletion

- Account deletion cascades through all `user_id` FKs.
- Uploaded résumés and rendered PDFs in object storage are deleted via a worker job triggered by account/document deletion.
- Soft-delete is **not** used for personal data — deletion is real, to honour privacy commitments ([security-privacy.md](security-privacy.md)).
