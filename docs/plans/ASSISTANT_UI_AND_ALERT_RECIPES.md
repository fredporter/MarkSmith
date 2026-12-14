# Assistant UI and alert recipes

## Available now

The Hub dashboard card `assistant-ui-vue` uses the installed Vue primitives. **Open** goes to `/assistant` with the active profile's conversation history and uFlow tools. **Style recipe** goes to `/recipes/assistant-ui`. Try Briefing, Checklist or Code, send a message, and reset. The preview creates a disposable thread, uses a local sample reply and never registers a toolkit or history writer.

The USX definition lives in `frontend-vue/src/recipes/assistant.ts`. The host supplies the runtime. Both mounts use AssistantSurface, AssistantMessageRow and AssistantTextPart. Markdown is rendered into an article and sanitised with DOMPurify. The preview omits the thread list so the samples fit on small screens. The Assistant settings link opens the local model controls.

## Planned alert suite

Extend the existing `alerts-suite` definition in `src/recipes/recipes.ts` and host it once in `OverlayLayer.vue`. Preserve the current inline alerts and confirmation dialog. Start with Vue transitions, Teleport, the existing Markdown renderer and USX tokens. No new UI framework, remote asset, daemon or second notification queue is needed for transient messages.

| Recipe | When to use it | Presentation and lifetime | Example |
|---|---|---|---|
| `curtain` | Work cannot safely continue until a decision is made | Cover the full viewport including the toolbar. One at a time, no timeout. Keep a safe cancel or recovery action visible. | Profile changed during a private document edit. Offer to return to the original profile or close the draft. |
| `toast` | A brief confirmation with no required action | Pop in at the bottom edge, clear after 5 seconds. Coalesce repeated successes. | **Draft saved** |
| `slide-temporary` | A change deserves context and an optional next step | Slide from the trailing edge. Allow 10 seconds of visible time. Pause on hover, focus or hidden tab. | **Report updated** with an optional link to review two changed rows. |
| `slide-persistent` | A decision, failure or conflict must remain available | Slide into the shared rail. No expiry. Show three cards and an accessible overflow count. Resolve explicitly or keep in the inbox. | **Two edits need review** with a link to compare a note and its local revision. |

Proposed timings and stack depth are defaults for usability testing. Long prose, important failures and required actions never rely on a timer. Use a curtain only for a genuine block. A routine background sync belongs in the rail.

### Data and ownership

Add a discriminated union under an optional `presentations` field. Keep v1 callers working through adapters. Use a stable event ID, severity, title, Markdown body, optional binder reference and an allowlisted action ID. Only the host supplies profile identity and callbacks. Toast and temporary variants accept a positive timeout. Curtain and persistent variants reject timeout fields. A persistent item requires a durable source ID.

Example fixture for the future style gallery

```json
{
  "id": "demo-note-conflict",
  "presentation": "slide-persistent",
  "severity": "warning",
  "title": "Two edits need review",
  "markdown": "Compare the **local revision** with the original note.",
  "sourceId": "demo-conflict-1",
  "action": "review-note"
}
```

- uCore owns presentation, active-profile filtering and focus. uFlow or the originating service owns pending work and its resolution. Rebuild persistent cards from outstanding source records after restart. Persist dismissal only against the same profile, source ID and revision. Dismissing a card must never approve work.
- Keep temporary items in memory. Use the current `useToast` entry point and `ToastOverlay`. Its four-item eviction rule and duration-zero setting cannot guarantee persistence. Never put actionable persistent records in that queue. Clean up timers on replacement, dismissal, overflow and unmount.
- Resolve all actions in a local registry and recheck access on click. Render a plain-text title and sanitised Markdown body. Reuse the Assistant prose path, restrict links to approved destinations and reject arbitrary HTML, styles, event handlers and executable URLs. Avoid injecting recipe content into the existing raw HTML popup slots.
- Use Material Symbols through UIcon, semantic severity tokens, and usx-btn controls. Support light and dark themes. At narrow widths use one column above the safe area, clear of the composer. Never stack an alert over a curtain. Queue non-urgent updates until the curtain closes.

### Implementation order and acceptance

1. **Contract and gallery.** Add typed fixtures and runtime validation. Provide an isolated preview with trigger, duplicate, pause, resolve and reset controls. Verify unknown actions, unsafe Markdown, invalid timeouts and cross-profile events fail safely.
2. **Transient lane.** Adapt toasts and add the temporary slide. Test timer cleanup with fake clocks, hover and keyboard pause, hidden tabs and repeated events. Announce once in a polite live region without moving focus.
3. **Persistent stack.** Group by source and revision, preserve order, expose overflow by keyboard and clear stale items on resolution. Test ten arrivals, reload, reconnection, binder changes and switching profiles. An unrelated toast cannot displace a pending decision.
4. **Curtain.** Use an accessible modal dialog with a labelled title, inert background, scroll lock, focus containment and focus restoration. Escape follows the safe cancellation path. With no safe dismissal, provide a keyboard-accessible recovery action. Test nested requests and reduced motion.
5. **Release check.** Verify all four at 390px and desktop widths, 200% zoom, keyboard only and reduced motion. Exercise long prose, code blocks, offline state and missing permissions. Keep the old alert entry points until each caller passes parity tests.
