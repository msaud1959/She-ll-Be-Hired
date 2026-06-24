# LaTeX Rendering Pipeline — She'll Be Hired

_Owner: Engineering · Renderer: Tectonic · Last updated: 2026-06-24_

## Why this design

ATS systems parse the *text* of a PDF. So the templates are deliberately plain:
single-column, standard fonts, real selectable text, standard section headings,
no images, no text inside graphics, no multi-column tables that scramble reading
order. The visual polish comes from typography and spacing, not graphics
([ADR-0006](../decisions/0006-tectonic-for-latex-rendering.md) explains the
choice of Tectonic over a full TeX Live install).

## Pipeline

```
generated content (JSON sections, evidence-validated)
      │
      ▼
1. select template  → latex_templates row → .tex.j2 file
      │
      ▼
2. render template  → Jinja2 with LaTeX-safe delimiters (<< >>, <% %>)
      │              every user value passes through latex_escape()
      ▼
3. compile          → tectonic --outdir <tmp> main.tex   (sandboxed worker)
      │              timeout LATEX_RENDER_TIMEOUT_SECONDS; no shell-escape
      ▼
4. store            → upload PDF to object storage, return storage_key
      │
      ▼
5. ATS check        → score the rendered/structured output
```

## LaTeX-safe templating

Jinja2 is configured with non-default delimiters so they don't collide with
LaTeX's own `{}` and `%`:

| Jinja construct | Delimiter in templates |
|-----------------|------------------------|
| expression | `<< value >>` |
| statement  | `<% for ... %>` |
| comment    | `<# ... #>` |

Every interpolated value is escaped via `latex_escape()`
([`backend/app/services/latex_renderer.py`](../../backend/app/services/latex_renderer.py)),
which neutralises `& % $ # _ { } ~ ^ \` so user content (e.g. "R&D", "C#",
"100%") can never break compilation or inject commands. This is also a security
control — see [security-privacy.md](security-privacy.md#latex-injection).

## Templates (seeded from `backend/latex_templates/`)

| Key | Name | Category | For |
|-----|------|----------|-----|
| `classic` | Classic Professional | classic | General, experienced professionals. |
| `modern_compact` | Modern Compact | modern | Dense one-page, mid-career. |
| `graduate` | Graduate | graduate | Students/new grads — education & projects forward. |
| `technical` | Technical / IT | technical | Engineers — skills matrix + projects. |
| `business` | Business / Project | business | BA/PM roles — impact & stakeholder language. |
| `academic` | Academic / Research | academic | Research/publications-forward. |

The MVP ships `classic`, `modern_compact`, and `graduate` enabled; the rest are
present and can be enabled via `latex_templates.is_active`.

## Sandboxing

- Tectonic runs with **no shell-escape**, in a worker container with a read-only
  template mount and a writable temp dir only, under a wall-clock timeout and a
  memory limit.
- Compilation happens in the worker tier, never in the API process, so a
  pathological document can't stall request handling.
- `LATEX_RENDER_MODE=service` routes compilation to a dedicated `renderer`
  container (defence-in-depth isolation); `subprocess` runs it in-worker for
  simpler local dev.

## Failure handling

- A non-zero Tectonic exit or timeout marks the generation `failed`, **releases
  the reserved credit**, captures the log tail for debugging, and surfaces a
  user-friendly error. Users are never charged for a failed render.
