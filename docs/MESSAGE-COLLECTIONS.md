# Message collections — iMessage, WhatsApp, Messenger, Instagram

Same collections/binder method as Reminders/Contacts/Notes. One `messages`
record kind, four sources, one combined **Messages** tab in SnackMachine →
Device (new/old order, ★ Important filter).

## Privacy scopes (opt-in per chat)

`collections.toml` per binder gains comma-separated allowlists:
`imessage_chats`, `whatsapp_chats`, `messenger_threads`,
`instagram_threads` (chat names or ids). **Empty allowlist syncs nothing.**
Binder audiences never merge: a chat only lands in binders that name it.
Sync rules (`sync-rules.toml`) default every message source **off**,
`device_to_vault` only — read-only is enforced in the store, adapter and
rules, not just the UI.

## Sources

- **iMessage**: local Apple Messages JXA pull, allowlisted chats only,
  recent 50 messages per chat, one conversation record per chat.
- **WhatsApp / Messenger / Instagram**: no approved local API; UI scraping
  is not used. Records enter via `POST /api/snackbar/messages/import`
  (normalised `{source, binder, records:[{chat_id, chat_name, messages}]}`,
  e.g. read by Muse connectors or a user export), filtered by the same
  allowlist, skipped otherwise.

## Drafts, never send

Sync cannot send, react, mark read, or delete on any source. Replies are
drafts for Fred's approval (`draft_reply`, `status: draft`, `send: false`);
sending is always a separate explicit act. WhatsApp read/search yes, send
no; iMessage send only on explicit say-so, never scheduled.

## Important: stars, flags, Apple VIP

Records carry `flags` (Apple Mail colour flags), `vip` (Apple Contacts VIP
group) and `starred`; any of them marks the record ★ important in the
combined Messages/Mail tools, with an Important-only filter.
