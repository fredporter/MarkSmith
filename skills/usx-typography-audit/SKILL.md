---
name: usx-typography-audit
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Scan and repair USX typography violations in uDOS UI and editor surfaces, including a rendered body that ignores the UI format. Use for font mismatches, unexpected serif or mono text, literal font stacks, display-rule faces, and standardised type size."
tier: deterministic
task: audit-typography
max_input: 6000
output: typography-fixes
escalate_on: rendered-proof-missing
---

# USX typography audit

Read `~/Public/global-knowledge/standards/USX-STYLE-SPEC.md` and
`PROSE-STANDARDS.md` for the distinction between UI, reader prose, and code.
Read `docs/USX-DISPLAY-RULE.md` for the approved display rule.
Follow the component's shared USX recipe before adding a scoped style.

## Display rule

- Font size across viewports and devices is standardised.
- User display settings still allow font and icon size plus and minus.
- System or reading font: Inter, Merriweather, JetBrains Mono.
- Gridcore faces: Press Start 2P and Bedstead.
- Prose code may use JetBrains Mono, Press Start 2P, or Bedstead.
- Light and dark switcher stays.

Bedstead is the teletext face. Press Start 2P is the terminal face.

## Scan and repair

1. Run `python3 skills/usx-typography-audit/scripts/scan.py --repo .`
   from the MarkSmith checkout. Pass one or more `--root` paths relative to
   the target repository to narrow the scan. Use
   `scripts/check_content_contract.py` for the wider token and contrast
   contract. The scan lists candidates. It cannot prove which CSS rule wins.
2. Reproduce the mismatch in the actual surface. Inspect computed
   `font-family` on body text and the root `data-font` preference. Compare
   Inter, Merriweather, and JetBrains Mono. On a Gridcore canvas compare
   Press Start 2P (Mode 1) and Bedstead (Mode 7). Inspect which rule
   overrides inheritance before editing.
3. Repair the owning recipe or component with the existing semantic tokens.
   Editor prose follows `--usx-font-family-ui`. Standalone readers keep
   `--usx-font-family-reading`. Code and code blocks keep a mono token, or
   a named Gridcore code face (Press Start 2P or Bedstead). Preserve
   Material Symbols, intentional GridCore fonts and bundled `@font-face`
   declarations. Avoid hard-coded faces and global overrides that would
   change unrelated surfaces.
4. Re-run the scan and verify the rendered paragraph under the three
   reading faces, plus a code block and a standalone reader when touched.
   Check light and dark. Record the selector, winning rule, minimal diff,
   and verification. Run the deterministic checks before using a model.
