# Binder-bundled dashboards

Yes — a dashboard can be bundled **inside** a binder. The config and the
human-readable spec live in the binder folder itself, and MarkSmith renders
the dashboard at the top of the binder view (Missions → select binder).
Nothing is copied into a separate app or Muse artifact, so the dashboard
travels with the binder and always reads the binder's own files live.

## Where it lives

In `~/Documents/Vault/<binder>/`:

- `binder.json` — a `dashboard` object (the machine config).
- `DASHBOARD.md` — the human-readable spec: what the dashboard shows, who
  maintains each widget, and the daily loop that refreshes it.

The Drive mirror (`~/Documents/Binder/<binder>/`) keeps the raw layer;
`_imports/` there feeds the Imports widget via `source_path` in
`binder.json`. Vault stays canonical; no binaries enter Vault.

## Config

```json
"dashboard": {
  "enabled": true,
  "title": "FST dashboard",
  "shows": [
    {"name": "Grindr The Opera", "detail": "Melbourne from 22 Jan, Sydney from 26 Feb 2027"}
  ],
  "widgets": ["shows", "tasks", "forecast", "documents", "contacts", "imports"]
}
```

- `shows` is declared in the binder (name + one-line detail) — the only
  hand-maintained part. Keep it in step with `BINDER.md`.
- Every other widget is computed live from the binder:
  - **Tasks** — open/done counts and next open items from `TASKS.md`.
  - **Forecast** — latest `docs/` record with "forecast" in title/filename
    (the seven-day forecast filed by the 10:00 spend-and-sales run).
  - **Documents** — record count and most recent `docs/*.md` titles.
  - **Contacts** — table rows in `CONTACTS.md` (count only, never details).
  - **Imports** — file count and latest file in `_imports/`
    (Vault first, then the mirror via `source_path`).

Binders without config get the default widgets when they carry operating
files; `{"enabled": false}` opts a binder out. FST (`fst`) and Baby Shark
(`baby-shark-live`) are seeded; their audiences never merge — each dashboard
reads only its own binder.

## API

`GET /api/binder/{binder_id}/dashboard` → `{dashboard: {...}}`, read-only.
Implementation: `backend/app/flow/binder_dashboard.py`,
`frontend-vue/src/surfaces/workflow/panels/BinderDashboardPanel.vue`
(USX tokens only, one card per widget).
