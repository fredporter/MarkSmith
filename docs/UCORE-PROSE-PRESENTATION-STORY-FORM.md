# uCore Prose — Presentation View & Story Form Spec

**Status:** Final
**Scope:** Front matter enhancement (Presentation View) + input format (Story Form)
**Goal:** Let continuous prose be authored in Markdown, then rendered as a non-scrolling, horizontally-paginated "Typeform-style" reading experience.

**Design principle — Universality:** uCore applies its own simple rules but is **non-destructive**. It never removes existing `---` / `***` / `___` from source, and never adds new ones unnecessarily. Source files remain valid, portable Markdown for other renderers.

Canonical copy for MarkSmith skills. New reading pages follow
[USX-PROSE-SURFACE.md](USX-PROSE-SURFACE.md) and this spec.

---

## 1. Concepts

### 1.1 Story Form (input format)
A Markdown authoring mode where prose is written as a **single continuous document**. Panels are declared implicitly by heading structure, not by horizontal rules. The author never thinks about slide boundaries while writing.

**Story Form rules:**
- Prose is written linearly, top to bottom, as normal Markdown.
- `##` (H2) marks the **start of a new panel**.
- `###` (H3) marks a **sub-section within a panel** (does not paginate).
- `---` / `***` / `___` are handled per the front-matter rule (§2.1, §3.4) — they are never deleted or rewritten in source.
- No HTML slide-wrapper syntax is required; any that exists is stripped from output (§2.3).

### 1.2 Presentation View (render mode)
The output mode that consumes Story Form and renders it as a **fixed-viewport, left-to-right panel sequence with no vertical scrolling**. Each panel occupies exactly one viewport. Navigation advances panel by panel.

**Presentation View guarantees:**
- One panel per viewport.
- Horizontal progression only (left → right).
- No vertical scroll within a panel.
- No visible separator lines between panels.
- Overflow is a hard error, not a scroll (see §5).
- Source is never mutated; all transforms are output-only.

---

## 2. Front Matter Enhancement

A new front-matter block activates Presentation View and selects Story Form as input.

```yaml
---
uCore:
  view: presentation        # activates Presentation View
  input: story-form         # declares Story Form authoring
  panel:
    splitOn: h2             # heading level that starts a new panel
    ignoreRules: auto       # auto | always | never
    stripSlideWrappers: true
    overflow: error         # error | clip | shrink
  nav:
    style: typeform         # progress indicator + advance-on-input
    showProgress: true
    allowBack: true
---
```

### 2.1 Field reference

| Field | Type | Default | Meaning |
|---|---|---|---|
| `uCore.view` | string | `document` | `presentation` enables Presentation View. |
| `uCore.input` | string | `markdown` | `story-form` enables Story Form parsing. |
| `panel.splitOn` | string | `h2` | Heading level (`h1`–`h6`) that begins a new panel. |
| `panel.ignoreRules` | string | `auto` | `auto` = ignore thematic breaks **only when no front matter is present**; `always` = always ignore; `never` = always honor. |
| `panel.stripSlideWrappers` | bool | `true` | Suppress HTML slide-wrapper lines in output. Always-on in Presentation View (§2.3). |
| `panel.overflow` | string | `error` | Behavior on viewport overflow: `error`, `clip`, `shrink`. |
| `nav.style` | string | `typeform` | Navigation model. `typeform` = one panel at a time, advance on input. |
| `nav.showProgress` | bool | `true` | Render progress indicator (e.g. `3 / 12`). |
| `nav.allowBack` | bool | `true` | Allow returning to previous panel. |

**`panel.ignoreRules: auto` resolution (at parse time):**

| Front matter present? | Resolves to | Thematic break behavior |
|---|---|---|
| Yes | `never` | Honored — render as section markers, participate in pagination |
| No | `always` | Ignored — parsed into AST for tooling, not rendered, not paginated |

Explicit overrides: `always` forces ignore even with front matter; `never` forces honor even without.

### 2.2 Fallback behavior

Presentation View must degrade gracefully if the renderer or theme does not support it.

**Fallback ladder (first match wins):**

1. **Native Presentation View** — `uCore.view: presentation` is honored. Story Form panels become viewports. Rule handling per §2.1; wrapper lines stripped per §2.3.
2. **Heading-divider fallback** — If the renderer supports heading-based pagination (e.g. Marp `headingDivider`), translate `panel.splitOn` to `headingDivider: <level>`. Thematic breaks follow the resolved `ignoreRules` rule. Wrapper lines stripped.
3. **Horizontal-rule fallback** — If only rule-based pagination is supported, uCore **synthesizes** pagination *in the render layer only* before each `panel.splitOn` heading. Source `---` are never rewritten; their handling follows the resolved `ignoreRules` rule. Wrapper lines stripped.
4. **Document fallback** — If no pagination is supported, render as a normal document. Emit a build warning: `Presentation View unsupported; rendered as document.` Thematic breaks follow the resolved `ignoreRules` rule. Wrapper lines stripped.

**Fallback invariants:**
- The author's source file is never rewritten or deleted from.
- No `---` / `***` / `___` is added to or removed from source in any tier; any synthesized breaks exist only in the render layer.
- `stripSlideWrappers: true` is honored in **every** tier, including tier 4.
- Any fallback below tier 1 emits a single diagnostic listing the tier used.

### 2.3 Unconditional suppression of slide wrappers

**HTML slide-wrapper lines are always stripped from output**, independent of front matter and not configurable off in Presentation View.

**What counts as a slide-wrapper line:**
- Raw `<section>`, `</section>`, `<div class="slide">`, `</div>` lines whose only role is slide container markup.
- Marp/Marpit directive comments that open or close a slide (e.g. `<!-- _class: ... -->` used as a wrapper opener, `<!-- _paginate -->`).
- Any HTML comment or tag line the parser identifies as a slide-boundary wrapper.

**Behavior:**
- Stripped at AST-normalization time, before layout.
- Stripped in **every** fallback tier (§2.2), including tier 4.
- Never triggers pagination and never renders.
- Removal is recorded in the parse manifest (`wrappersStripped: N`) for tooling.
- **Source is not modified** — stripping is output-only.

**Rationale:** wrapper markup is a rendering concern, not author intent; suppressing it keeps Story Form output portable across renderers without touching the file.

---

## 3. Story Form Input Format — Step by Step

### Step 1 — Declare the mode
Add the front-matter block from §2 at the top of the file.

### Step 2 — Write prose linearly
Write the document as continuous prose. Do not insert manual page breaks.

```markdown
---
uCore:
  view: presentation
  input: story-form
  panel:
    splitOn: h2
    ignoreRules: auto
---

# Opening

Some introductory prose that belongs to the first panel.

---

## First Question

Prose for the first interactive panel.

---

## Second Question

Prose for the second panel.

### A sub-point

This stays inside the second panel.
```

### Step 3 — Mark panels with headings
Every `##` begins a new panel. Content before the first `##` (including the `#` title) forms an implicit **panel 0**.

### Step 4 — Thematic break handling
Thematic breaks (`---`, `***`, `___`) are handled by the resolved `ignoreRules` value:

- **Front matter present (default `auto` → `never`):** breaks are **honored**. They render as section markers and participate in pagination per the active view.
- **No front matter (`auto` → `always`):** breaks are **ignored**. Parsed into the AST for tooling (outline/export) but neither rendered nor paginated.
- Explicit override: `ignoreRules: always` forces ignore even with front matter; `ignoreRules: never` forces honor even without.

In **all** cases: source breaks are neither added nor removed; HTML slide-wrapper lines are stripped from output (§2.3).

### Step 5 — Let the renderer paginate
Presentation View walks the AST, starts a new viewport at each `splitOn` heading, and emits one panel per viewport. Pagination is a render-layer concern; it never rewrites source.

### Step 6 — Validate overflow
After layout, each panel is measured against the viewport. On overflow, apply the `panel.overflow` policy (§5).

---

## 4. Panel Model

Each panel is a self-contained render unit:

```
Panel {
  index: int
  heading: Node?        // the splitOn heading that opened it (null for panel 0)
  blocks: Block[]       // prose, lists, code, tables, etc.
  subSections: Node[]   // h3+ content, kept inline
  overflow: bool        // set after layout measurement
}
```

**Panel invariants:**
- A panel never contains a `splitOn` heading (it is consumed as the panel opener).
- Thematic breaks follow the resolved `ignoreRules` rule; when ignored they remain in the source AST but are excluded from `blocks`.
- Sub-headings (`h3`+) remain inside the panel and do not split it.
- Slide-wrapper lines never appear in `blocks` or `subSections`.

---

## 5. Overflow Policy

| Policy | Behavior | Use case |
|---|---|---|
| `error` (default) | Build fails with the offending panel index and line count. | Authoring discipline; CI enforcement. |
| `clip` | Content beyond viewport is hidden; a warning is emitted. | Legacy prose migration. |
| `shrink` | Panel font-size scales down to fit, floor at 60% of base. | Dense reference decks. |

**Diagnostic format:**

```
uCore: panel 4 overflows viewport (18 lines > 15 allowed)
  source: line 87, heading "## Third Question"
  policy: error
```

---

## 6. Navigation (Typeform style)

- **Advance:** Enter, Space, →, or click/tap the advance affordance.
- **Back:** Shift+Enter, ←, or back affordance (if `nav.allowBack`).
- **Progress:** rendered per `nav.showProgress` (e.g. `3 / 12` or a progress bar).
- **Focus:** only the active panel is in the tab order; inactive panels are `aria-hidden="true"` and `inert`.
- **No scroll:** the viewport is fixed; `overflow: hidden` on the panel container.

---

## 7. Acceptance Criteria

1. Given a Story Form file with `splitOn: h2` and front matter present, the renderer produces exactly `count(h2) + 1` panels, and thematic breaks are honored.
2. Given a Story Form file with **no** front matter, thematic breaks produce no visible output and no pagination.
3. HTML slide-wrapper lines produce no visible output and no pagination in **all** cases (with or without front matter, every fallback tier).
4. **Source preservation:** no `---` / `***` / `___` is added to or removed from source in any tier; any synthesized pagination breaks exist only in the render layer.
5. Each panel fits its viewport under `overflow: error`; otherwise the build fails with the §5 diagnostic.
6. Under fallback tier 2, `headingDivider` equals `panel.splitOn`; wrapper lines remain stripped.
7. Under fallback tier 3, synthesized render-layer breaks appear before each `splitOn` heading; source `---` are honored when front matter is present and suppressed when absent; wrapper lines remain stripped; source file is byte-identical after render.
8. Under fallback tier 4, a warning is emitted; thematic breaks follow the front-matter rule (honored with FM, suppressed without); wrapper lines remain stripped.
9. Navigation advances exactly one panel per input event; no vertical scroll occurs in tiers 1–3.

---

## 8. Out of Scope

- Auto-splitting a single over-long paragraph across panels (author must split).
- Animation/transition timing between panels.
- Non-heading panel triggers (e.g. front-matter arrays of markers) — deferred.
- Editing/round-tripping Story Form back to source from the rendered view.
- Rewriting or normalizing thematic breaks in source.
