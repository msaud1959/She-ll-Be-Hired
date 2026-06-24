# She'll Be Hired — Web (Next.js)

The customer-facing web client. Talks **only** to the FastAPI `/api/v1` surface
via the typed client in [`src/lib/api.ts`](src/lib/api.ts) — no secrets, no AI
calls in the browser (ADR-0002).

## Run

```bash
cp .env.local.example .env.local      # point NEXT_PUBLIC_API_BASE_URL at the API
npm install
npm run dev                            # http://localhost:3000
```

The backend must be running (`make up` from the repo root).

## Structure

```
src/
├── app/
│   ├── page.tsx          landing (marketing/SEO surface)
│   ├── login/            sign up / log in
│   └── dashboard/        paste a job ad → generate a tailored application
├── lib/api.ts            typed API client + auth token handling
└── styles/globals.css    Tailwind
```

## Scope

This is the MVP shell: auth, the core "paste a job → generate" loop, credit
display, and the applications list. The guided onboarding questionnaire, PDF
preview/streaming, and chat-editing UI are the next milestone
([../docs/ROADMAP.md](../docs/ROADMAP.md), M1).
