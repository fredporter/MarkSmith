# Copyable recipe: alerts-suite

Alert and notification patterns. Status stays meaningful in words, not
colour alone. Warnings use `--usx-color-warning`.

Fixture: `alerts-suite.json`. Live owner: Workflow Queue curtain and
shared toast / overlay composables.

## Markup to copy

```html
<div class="usx-page usx-page--1col">
  <div class="usx-callout usx-callout--warning" role="status">
    <strong>Queue paused</strong>
    <p>Three runs are waiting. Resume when the host is ready.</p>
    <button type="button" class="usx-btn">Resume queue</button>
  </div>
</div>
```

## Rules this copy carries

- USX Recipe chrome: `.usx-btn`, `UIcon`, 48px controls, no inline styles.
- Callouts use `.usx-callout*` from the prose sheet when the alert sits
  on a reading page.
- Destructive actions keep an explicit label and confirmation.
