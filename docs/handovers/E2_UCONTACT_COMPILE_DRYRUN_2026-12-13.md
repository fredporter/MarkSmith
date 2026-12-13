# E2 `[e62b9]` — uContact Phase A: dry-run compile to Vault markdown

Card `e62b9` · 2026-12-13 · pinned base
`f8d5935c76fdabf081740696f3788d3349c850ae`. Local `main` only; nothing
pushed, no PR, no branch, no worktree. **Zero files were written to
`~/Documents/Vault/Contacts/`** — in fact the CLI has no write mode at all
(there is deliberately no `--write` flag), so that guarantee is structural,
not conventional. Phase B (actual Vault writes + a Vault git commit) needs
its own reviewed card after this report is approved.

## S1 — Source reconciliation (read-only probe)

| Source | Contacts | Notes |
| --- | ---: | --- |
| CollectionStore (`default`, `contacts`) | 1,847 | All 1,847 carry a `contacts:<apple-id>` replica on the Apple connection `7ec4a066…`; 0 deleted/merged. Carries note/company/jobtitle/groups/vip. |
| Taxonomy index (`$UDOS_HOME/contacts/index/`, Dec 1 rebuild) | 1,834 | `index.json` count; 13 store records added since. Lossy (no Apple id, note, groups, jobtitle). |
| Card expectation | 1,834 | Matches the Dec 1 index. The store is 13 ahead — the import/index commit `b46f1ba` and the Vault guard commit `57aa1fb` are both ancestors on `main` (verified). |

Decision taken (plan Decision 1, recommended option): **the CollectionStore
is the source**, scoped with `--connection 7ec4a066…`. The 1,834 → 1,847
drift is recorded here rather than silently rounded; the dry run below is
over all 1,847. Field coverage over the store input: Apple id 1,847 ·
company 722 · jobtitle 188 · note 12 · groups 3 (`GST`) · VIP 0 · emails
982 · phones 968.

## What was built

- `backend/app/services/contacts_compile.py` (`ucore.contacts.compile/1`,
  actor `ucontact-compile`) — pure service: normalisers (store record +
  Apple-dump person), `classify`, channel check, deterministic renderer
  (`ucore.contact/1` frontmatter + H1 + verbatim note + Contact section;
  no timestamps/run ids inside the file), flat path planner
  (`Contacts/<slug>--<sha256(apple_id)[:12]>.md`), report builder,
  store loader joining replicas, redaction helpers. Reuses
  `contacts_dedupe.parse_dump`/`group_duplicates` and
  `connections.reconcile.duplicate_candidates`; no existing service edited.
- `scripts/contacts_compile.py` — `--dry-run` (only mode), `--profile`,
  `--connection`, `--report-out`, `--examples N`, `--json`.
- `backend/tests/test_contacts_compile.py` — 23 tests (every reason code,
  channel thresholds, deterministic render/frontmatter round-trip via
  `vault_file_discovery.parse_frontmatter`, same-name distinct paths,
  shuffle-stability, oversized-note flagging, strong/weak duplicates,
  store-replica fixtures, dry-run writes only the report).

Classifier: exactly one disposition per record. Non-human reasons, checked
before channel: `company-only` (title ≡ company, or title empty with a
company), `no-person-name`, `generic-mailbox` (name or email local-part in
info/sales/support/…), `org-suffix` (…Ltd/Inc/LLC/GmbH/…). Company alone
never rejects. `person-no-channel` is a sub-bucket of persons (no valid
email and no valid phone; phone validity ≥ 7 digits, mirroring dedupe).
Rejected records get no file in Phase A — report appendix only.

## Dry run (S5) — counts and examples

Run: `python3 scripts/contacts_compile.py --dry-run --profile default
--connection 7ec4a066… --report-out $UDOS_HOME/flow/archive/ucontact-compile-e62b9-run1/`
(+ a second identical run at `…-run2/`). Full private report (real
examples) stays under `$UDOS_HOME/flow/archive/`; this handover carries
counts and masked examples only.

| Bucket | Count |
| --- | ---: |
| Input records (store) | 1,847 |
| Persons (would compile) | 1,762 |
| Non-human (no file in Phase A) | 85 |
| — company-only | 13 |
| — no-person-name | 0 |
| — generic-mailbox | 71 |
| — org-suffix | 1 |
| Persons with no channel | 3 |
| Persons email-only / phone-only / both | 799 / 861 / 99 |
| Missing Apple id | 0 |
| Oversized rendered files (>1 MiB guard) | 0 |
| Proposed path collisions | 0 |

Duplicates (report only — nothing merged, no keeper applied):

- Apple clusters (shared email / ≥9-digit phone): **4 clusters, 5 redundant**
  (sizes 3, 2, 2, 2); 0 records skipped for missing Apple id.
- Store pairs (`duplicate_candidates`): **200 = cap hit** — 3 strong
  (all shared-email, forming one 3-record set) + 197 title-only weak.
  The cap is flagged in the report (`store_pairs_capped_at_200`); the weak
  tail is therefore truncated by design of the reused engine, not by this
  card. Weak pairs are same-title only and need human review before any
  Phase B merge discussion.

Masked examples (title initial + `***`; domains kept, local-parts masked —
full values only in the private archive report):

| Bucket | Example (masked) |
| --- | --- |
| person | `A***` — `a***@strive25.com`, email-only |
| person | `A***` — `a***@gmail.com`, `***06`, both channels |
| person-no-channel | `M***`, `P***` — no email, no ≥7-digit phone |
| non-human/company-only | `A***` (company `***`) — `t***@audiencerepublic.com` |
| non-human/generic-mailbox | `A***` — `i***@backofchapel.com` |
| non-human/org-suffix | `G***` — `***78`, phone-only |

Field gaps, stated plainly: the Apple/store dump carries no postal
addresses, URLs, birthdays or photos, so Vault markdown will be lossy
versus Apple Contacts. Notes exist on only 12 of 1,847 records; groups on
3; VIP on 0. No note approaches the 1 MiB Vault guard limit.

## Vault layout proposed for Phase B review

```
~/Documents/Vault/Contacts/
└── <slugified-name>--<sha256(apple_id)[:12]>.md   # 1,762 files proposed
```

Flat layout (slug for readability, 12-hex Apple-id hash for stability and
collision-safety; cf. the opaque-hex precedent in `Vault/Connections/`).
Non-human records get no file. Identity inside each file: `contact_id` +
`apple_id`; the hash seed is the Apple id (store id as fallback).

## Verification (S6)

- Idempotency: run1 vs run2 `report.json` with `run_id`/`generated_at`/
  report paths normalised → **identical** (same 1,762 proposed files,
  same per-file SHA-256 list, same input hash
  `b4de4a178db952ba2bcb40beaf0648f3ee40ab551c66e7c036c0c6a510ca79f4`).
  A second run therefore proposes no change.
- Zero Vault writes: `~/Documents/Vault/Contacts` still does not exist;
  `git -C ~/Documents/Vault status --porcelain` hash unchanged
  before/after (`3d64029a…`, pre-existing unrelated dirty state untouched).
- `python3 scripts/vault_git_guard.py --check` → no problems (mode 0700,
  2,822 tracked files).
- `python3 scripts/check_home_path_policy.py` → OK (staged diff).
- `pytest tests/test_contacts_compile.py tests/test_contacts_dedupe.py`
  → green (23 new + dedupe regressions). Frontend type-check/test: **N/A —
  no frontend diff** (stated, not skipped silently).

## Decisions recorded / deferred

Decisions 1–6 from the plan were taken as its recommended options (store
source + named Apple connection; flat slug+hash layout; stated reason
codes with non-human precedence; email-or-phone channel at ≥7 digits;
private full report + masked handover, 10 examples/bucket; archive under
`$UDOS_HOME/flow/archive/` via settings, never a literal home path).

Deferred explicitly: Vault writes and the Vault commit (Phase B, after
report approval — Decision 7, operator review); any duplicate merging;
editing Apple Contacts or the store; photos/vCard/binaries (text-only
guard forbids them anyway); incremental/watch sync; any UI surface.
