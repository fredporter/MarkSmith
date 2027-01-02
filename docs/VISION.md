# Vision — the Swiss-army library

Fred Porter, 28 December 2026. This is the canonical statement; module
READMEs carry a short form and link here.

## What this is

An extensive library of **Skills, Snacks and markdown (memory)** that users
arrange their own way — a Swiss-army knife, not a monolith. Every element
must **break off and just work standalone**: a cut-down module installs on
an older machine, runs without the rest of the family, and earns its keep
or is retired. The user and their **home network are the centre of the
universe**; the system is **offline-first** and keeps working when the
grid goes down.

- **Skills** — assistive know-how for user workflows (general knowledge,
  low-power agents). Coding agents are for advanced development/backend
  and for building and enhancing the skillset.
- **Snacks** — small attachable modules (SnackMachine owns the runtime;
  SnackMachine owns the catalogue). Integrations are scheduled Snacks
  that pull results back into a Binder.
- **Markdown memory** — vaults and binders are the source of truth.
  Plain text, git-friendly, no proprietary lock-in: **rid proprietary
  software** wherever a lean open replacement does the job.
- **Sonic Screwdriver** — Terminal operations: install, update, host
  checks, module arrange, Setup Stories. Anything set up by hand is
  unfinished until Sonic reproduces it on the next host.
- **CmMint** — the Desktop: Classic Modern / Flat Modern on Mint.
- **Macs are first-class** alongside Linux. Land names: **everland**
  (Dell, always-on Linux), **agentdigital** (iMac, always-on Apple),
  **wonderland** (MacBook workstation).
- **Depot** pins third-party software: anything outsourceable via Depot
  is **no maintenance** for us. Our code stays lean — a well-documented
  lean runtime over an overdeveloped undocumented product.
- **HomeNook and Groovebox are products** — kept, not appliances to be
  replaced by pinned upstreams.
- **Social is push-only**: Space feeds push out; posts are drafts only,
  unscheduled, until Fred explicitly approves. **Media slots** update
  the historical feed in place (R2 purge/overwrite), so a corrected
  image fixes every past post that used it.
- Secrets live only in the SnackMachine Secret Store. Sync, never duplicate:
  one home per thing, mirrors elsewhere.

## Documentation rules (this reorganisation)

1. **General docs** (user-facing guides, vision, module roles) stay clean
   and current in the owning repo's `docs/` root or `docs/guides/`.
2. **Specs** are contracts: indexed from `docs/specs/README.md` in
   MarkSmith (and each module's docs index), separated from notes.
3. **Developer notes** — handovers, sprint plans, audits, ledgers,
   verification reports — live in `docs/developer-notes/` of the repo
   they belong to, never mixed into general docs.
4. A doc about another module belongs in **that module's repo**; the old
   location keeps a redirect stub. Moves are logged old -> new; no
   information is deleted.
