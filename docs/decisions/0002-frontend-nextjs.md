# ADR-0002 — Next.js (App Router) for the web client

**Status:** Accepted · **Date:** 2026-06-24

## Context
We need a marketing site (SEO-driven GTM in the business plan) **and** an
authenticated app with chat-style onboarding, PDF preview, and a billing surface.

## Decision
Use **Next.js (App Router, TypeScript)** with Tailwind CSS. Server components for
the public/SEO surface; client components + SSE for the chat and generation flows.
A thin typed API client talks only to FastAPI `/api/v1`.

## Alternatives considered
- **Plain React (Vite SPA)** — simpler, but no first-class SSR for the SEO
  landing pages that the GTM depends on.
- **SvelteKit / Remix** — capable, but Next.js has the largest ecosystem and
  hiring pool, lowering execution risk for a small team.

## Consequences
- ✅ One framework covers SEO marketing pages and the app shell.
- ✅ Strong DX, large talent pool, easy hosting (static/edge for marketing,
  node for dynamic).
- ⚠️ Must keep all secrets and AI calls server-side (in FastAPI), never in the
  browser bundle — enforced by the API boundary.
