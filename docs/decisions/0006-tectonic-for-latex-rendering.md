# ADR-0006 — Tectonic for LaTeX → PDF

**Status:** Accepted · **Date:** 2026-06-24

## Context
We render résumés from LaTeX templates to PDF on the server, on demand, for many
users. We need reproducible output, a fast cold start, and a small, sandboxable
footprint — without shipping a multi-GB TeX Live install.

## Decision
Use **Tectonic** (a self-contained, modern TeX engine). It fetches only the
packages a document needs and caches them, runs deterministically, and is easy to
run with **no shell-escape** inside a sandboxed worker/container.

## Alternatives considered
- **Full TeX Live + `latexmk`** — battle-tested but huge (GBs), slower cold
  starts, larger attack surface, fiddlier to pin reproducibly.
- **HTML/CSS → PDF (wkhtmltopdf / headless Chrome)** — easier styling, but worse
  typographic control for résumés and a heavier, riskier headless-browser
  dependency; LaTeX is the spec's explicit requirement.

## Consequences
- ✅ Reproducible, self-contained, smaller image, quick cold start.
- ✅ No-shell-escape + sandbox makes the renderer safe against crafted documents
  ([security-privacy.md](../engineering/security-privacy.md#latex-injection)).
- ✅ The renderer is pluggable: `LATEX_RENDER_MODE=subprocess|service` lets us run
  it in-worker for dev or as an isolated container in prod.
- ⚠️ First render of a new package set incurs a one-time fetch; mitigated by a
  warmed package cache baked into the renderer image.
