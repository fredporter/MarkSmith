# Copyable recipe: settings-form

Settings page. Follow USX Recipe: AppShell, `.usx-btn`, 48px controls,
`usx-page usx-page--2col` as the live copy target on System preferences.

Fixture: `settings-form.json`. Live owner: System Device Settings.

## Markup to copy

```html
<div class="usx-page usx-page--2col">
  <section class="usx-card">
    <h2>Appearance</h2>
    <label class="usx-field">
      Colour scheme
      <span class="usx-picker">
        <select>
          <option>Light</option>
          <option>Dark</option>
          <option>System</option>
        </select>
      </span>
    </label>
    <div class="usx-btn-row">
      <button type="button" class="usx-btn" aria-label="Decrease font size">−</button>
      <button type="button" class="usx-btn" aria-label="Increase font size">+</button>
      <button type="button" class="usx-btn" aria-label="Decrease icon size">−</button>
      <button type="button" class="usx-btn" aria-label="Increase icon size">+</button>
    </div>
  </section>
</div>
```

## Rules this copy carries

- Display rule: standardised font size; font and icon plus/minus;
  Inter / Merriweather / JetBrains Mono; Press Start 2P and Bedstead
  available as Prose code faces; light/dark switcher stays.
- Pickers use the chevron-in-a-box control. Bare `<select>` is debt.
- No inline styles. Semantic tokens only.
