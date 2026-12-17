---
name: usx-typography-audit
description: Scan and repair USX typography violations in uDOS UI and editor surfaces, including a rendered body that ignores the UI format. Use for font mismatches, unexpected serif or mono text, and literal font stacks in USX recipes.
---

# USX typography audit

Read `~/Public/global-knowledge/standards/USX-STYLE-SPEC.md` and
`PROSE-STANDARDS.md` for the distinction between UI, reader prose, and code.
Follow the component's shared USX recipe before adding a scoped style.

1. Run `python3 skills/usx-typography-audit/scripts/scan.py --repo ../uCore`
   from uEngineering. Pass one or more `--root` paths relative to the target
   repository to narrow the scan. Use the existing
   `uCore/scripts/check_content_contract.py` for the wider token and contrast
   contract. The scan lists candidates. It cannot prove which CSS rule wins.
2. Reproduce the mismatch in the actual surface. Inspect computed
   `font-family` on body text and the root `data-font` preference. Compare
   Sans Serif (bundled Inter), Sans (system sans), and Monocode (JetBrains
   Mono). Inspect which rule overrides inheritance before editing.
3. Repair the owning recipe or component with the existing semantic tokens.
   Editor prose follows `--usx-font-family-ui`. Standalone readers keep
   `--usx-font-family-reading`. Code and code blocks keep the mono token.
   Preserve Material Symbols, intentional GridCore fonts and bundled
   `@font-face` declarations. Avoid hard-coded faces and global overrides
   that would change unrelated surfaces.
4. Re-run the scan and verify the rendered paragraph under all three
   formats, plus a code block and a standalone reader when touched. Record
   the selector, winning rule, minimal diff, and verification on the
   Engineering card. Run the deterministic checks before using a model.
