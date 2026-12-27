/**
 * @module stores/settings
 * @description Global settings — font, size, palette, light/dark.
 * Ported from useGlobalSettings.ts (React).
 */
import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import { UCORE_BASE } from '../api/base'

export type FontStyle = 'inter' | 'merriweather' | 'jetbrains-mono'
export const fontOptions = {
  inter: 'Inter',
  merriweather: 'Merriweather',
  'jetbrains-mono': 'JetBrains Mono',
} as const
const fontTokenVar: Record<FontStyle, string> = {
  inter: '--usx-font-family-sans',
  merriweather: '--usx-font-family-serif',
  'jetbrains-mono': '--usx-font-family-mono',
}
export function migrateFont(value: unknown): FontStyle | null {
  if (value === 'inter' || value === 'merriweather' || value === 'jetbrains-mono') return value
  if (value === 'system' || value === 'sans') return 'inter'
  if (value === 'serif') return 'merriweather'
  if (value === 'mono') return 'jetbrains-mono'
  return null
}
export type Palette = 'default' | 'ocean' | 'forest' | 'sunset'
export type ThemeMode = 'light' | 'dark' | 'system'
// Theme is USX only. Kingdom/Hitchhiker's/Stranger Things/Lonely Planet/
// NetHack survive as Terminally verbiage variants: wording and labels only,
// never colours or style tokens. Spec: docs/THEME-PACKS-AND-ACCOUNTS.md
export const themePacks = {
  usx: 'USX',
} as const
export type ThemePack = keyof typeof themePacks

export const terminallyVerbiagePacks = {
  'terminally-kingdom': 'Kingdom',
  'terminally-hitchhikers': "Hitchhiker's Guide",
  'terminally-stranger-things': 'Stranger Things',
  'terminally-lonely-planet': 'Lonely Planet',
  'terminally-nethack': 'NetHack',
} as const

export const verbiagePacks = {
  standard: 'Standard',
  storytelling: 'Storytelling',
  plain: 'Plain language',
  technical: 'Technical',
  ...terminallyVerbiagePacks,
} as const
export type VerbiagePack = keyof typeof verbiagePacks

/** Legacy non-USX theme pack id -> Terminally verbiage variant. */
export function migrateThemePackToVerbiage(value: unknown): VerbiagePack | null {
  if (typeof value !== 'string' || value === 'usx') return null
  const migrated = `terminally-${value}` as VerbiagePack
  return Object.hasOwn(terminallyVerbiagePacks, migrated) ? migrated : null
}
export type ReadingFont = FontStyle
export type CodeFace = 'jetbrains-mono' | 'press-start-2p' | 'bedstead'
export const codeFaceOptions = {
  'jetbrains-mono': 'JetBrains Mono',
  'press-start-2p': 'Press Start 2P',
  bedstead: 'Bedstead',
} as const
const codeFaceFamily: Record<CodeFace, string> = {
  'jetbrains-mono': 'var(--usx-font-family-mono)',
  'press-start-2p': 'var(--usx-font-family-press-start)',
  bedstead: 'var(--usx-font-family-bedstead)',
}
const pendingThemeKey = 'ucore.preferences.pending-theme'

function pendingTheme(value?: ThemeMode | null): ThemeMode | null {
  try {
    const storage = globalThis.localStorage
    if (value === null) storage?.removeItem(pendingThemeKey)
    else if (value !== undefined) storage?.setItem(pendingThemeKey, value)
    const stored = storage?.getItem(pendingThemeKey)
    return stored === 'light' || stored === 'dark' || stored === 'system' ? stored : stored === 'auto' ? 'system' : null
  } catch {
    return null
  }
}

const legacyVerbiageKey = 'ucore.document.terminology'

/** Storage can be absent (Node test runs, privacy modes); preference sync must not care. */
function readLegacyVerbiage(): boolean {
  try {
    return globalThis.localStorage?.getItem(legacyVerbiageKey) === 'storytelling'
  } catch {
    return false
  }
}

function hasLegacyVerbiage(): boolean {
  try {
    return globalThis.localStorage?.getItem(legacyVerbiageKey) != null
  } catch {
    return false
  }
}

function clearLegacyVerbiage(): void {
  try {
    globalThis.localStorage?.removeItem(legacyVerbiageKey)
  } catch {
    /* storage unavailable: nothing to clear */
  }
}

export const useSettingsStore = defineStore('settings', () => {
  const fontStyle = ref<FontStyle>('inter')
  const fontSize = ref<number>(16)
  const iconSize = ref<number>(20)
  const codeFace = ref<CodeFace>('jetbrains-mono')
  const verbiagePack = ref<VerbiagePack>(
    readLegacyVerbiage() ? 'storytelling' : 'standard',
  )
  const readingFont = ref<ReadingFont>('merriweather')
  function setReadingFont(value: ReadingFont) { readingFont.value = value }
  const palette = ref<Palette>('default')
  const themeMode = ref<ThemeMode>('system')
  const themePack = ref<ThemePack>('usx')
  const defaultModel = ref('auto')
  const advancedView = ref(false)
  const kanbanAutoStart = ref(false)
  const initialized = ref(false)
  const syncError = ref('')
  let saveQueue = Promise.resolve()
  let syncTimer: ReturnType<typeof setTimeout> | undefined

  function setFontStyle(style: FontStyle) {
    fontStyle.value = style
  }

  function setFontSize(size: number) {
    fontSize.value = Math.max(12, Math.min(24, size))
  }

  function stepFontSize(delta: number) {
    setFontSize(fontSize.value + delta)
  }

  function setIconSize(size: number) {
    iconSize.value = Math.max(12, Math.min(32, size))
  }

  function stepIconSize(delta: number) {
    setIconSize(iconSize.value + delta)
  }

  function setCodeFace(face: CodeFace) {
    if (face === 'jetbrains-mono' || face === 'press-start-2p' || face === 'bedstead') {
      codeFace.value = face
    }
  }

  function setPalette(p: Palette) {
    palette.value = p
  }

  function setThemePack(pack: ThemePack) { themePack.value = 'usx'; void pack }
  function setVerbiagePack(pack: VerbiagePack) { verbiagePack.value = pack }
  function setThemeMode(mode: ThemeMode) {
    pendingTheme(mode)
    themeMode.value = mode
  }

  function setDefaultModel(model: string) {
    defaultModel.value = model
  }

  function setAdvancedView(enabled: boolean) { advancedView.value = enabled }

  function setKanbanAutoStart(enabled: boolean) { kanbanAutoStart.value = enabled }

  function applyPreferences(value: Record<string, unknown>) {
    const savedVerbiage = value.verbiagePack ?? value.terminologyPack
    if (typeof savedVerbiage === 'string' && Object.hasOwn(verbiagePacks, savedVerbiage)) verbiagePack.value = savedVerbiage as VerbiagePack
    const migratedReading = migrateFont(value.readingFont)
    if (migratedReading) readingFont.value = migratedReading
    if (typeof value.advancedView === 'boolean') advancedView.value = value.advancedView
    if (typeof value.kanbanAutoStart === 'boolean') kanbanAutoStart.value = value.kanbanAutoStart
    const migratedInterface = migrateFont(value.fontStyle)
    if (migratedInterface) fontStyle.value = migratedInterface
    if (typeof value.fontSize === 'number') setFontSize(value.fontSize)
    if (typeof value.iconSize === 'number') setIconSize(value.iconSize)
    if (value.codeFace === 'jetbrains-mono' || value.codeFace === 'press-start-2p' || value.codeFace === 'bedstead') {
      codeFace.value = value.codeFace
    }
    if (value.palette === 'default' || value.palette === 'ocean' || value.palette === 'forest' || value.palette === 'sunset') palette.value = value.palette
    themePack.value = 'usx'
    const migratedVerbiage = migrateThemePackToVerbiage(value.themePack)
    if (migratedVerbiage && savedVerbiage === undefined) verbiagePack.value = migratedVerbiage
    if (value.themeMode === 'light' || value.themeMode === 'dark' || value.themeMode === 'system') themeMode.value = value.themeMode
    else if (value.themeMode === 'auto') themeMode.value = 'system'
    if (typeof value.defaultModel === 'string') defaultModel.value = value.defaultModel
  }

  function snapshot() {
    return { verbiagePack: verbiagePack.value, readingFont: readingFont.value, fontStyle: fontStyle.value, fontSize: fontSize.value, iconSize: iconSize.value, codeFace: codeFace.value, palette: palette.value, themeMode: themeMode.value, themePack: themePack.value, defaultModel: defaultModel.value, advancedView: advancedView.value, kanbanAutoStart: kanbanAutoStart.value }
  }

  // Track individual edits so a delayed profile load can still supply other fields.
  const pending = ref<Record<string, unknown>>({})
  let tracking = false
  watch(snapshot, (next, previous) => {
    if (!tracking) return
    for (const field of Object.keys(next) as (keyof typeof next)[]) {
      if (next[field] !== previous[field]) pending.value[field] = next[field]
    }
    if (!initialized.value) return
    clearTimeout(syncTimer)
    syncTimer = setTimeout(() => void save(), 250)
  }, { flush: 'sync' })

  function save() {
    clearTimeout(syncTimer)
    const requested = snapshot()
    saveQueue = saveQueue.then(() => saveSnapshot(requested))
    return saveQueue
  }

  async function saveSnapshot(requested: ReturnType<typeof snapshot>) {
    try {
      const response = await fetch(`${UCORE_BASE}/api/user/preferences`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ preferences: requested }), signal: AbortSignal.timeout(3000),
      })
      if (!response.ok) throw new Error(`Preferences returned ${response.status}`)
      if (pendingTheme() === requested.themeMode) pendingTheme(null)
      for (const [field, value] of Object.entries(requested)) {
        if (pending.value[field] === value) delete pending.value[field]
      }
      clearLegacyVerbiage()
      syncError.value = ''
    } catch (exc) {
      syncError.value = exc instanceof Error ? exc.message : 'Preference sync unavailable'
    }
  }

  async function initialize() {
    tracking = false
    applyPreferences(pending.value)
    const localTheme = pendingTheme()
    if (localTheme) themeMode.value = localTheme
    tracking = true
    try {
      const response = await fetch(`${UCORE_BASE}/api/user/preferences`, { signal: AbortSignal.timeout(3000) })
      if (!response.ok) throw new Error(`Preferences returned ${response.status}`)
      const data = await response.json()
      const saved = data.preferences
      initialized.value = true
      if (saved && Object.keys(saved).length) {
        const unsavedTheme = pendingTheme()
        tracking = false
        applyPreferences({ ...saved, ...pending.value, ...(unsavedTheme ? { themeMode: unsavedTheme } : {}) })
        tracking = true
        if (unsavedTheme || Object.keys(pending.value).length) {
          await save()
          return
        }
        if (saved.verbiagePack === undefined && saved.terminologyPack === undefined && hasLegacyVerbiage()) {
          await save()
          return
        }
      } else {
        await save() // migrate the already-hydrated Pinia/localStorage state
        return
      }
      syncError.value = ''
    } catch (exc) {
      syncError.value = exc instanceof Error ? exc.message : 'Using local preferences'
    } finally {
      initialized.value = true
      tracking = true
    }
  }

  function applyTheme() {
    // The workflow store reads advancedView from here, so this store can be
    // created outside a DOM (node tests, SSR); theming is browser-only.
    if (typeof document === 'undefined') return
    const root = document.documentElement
    const scale = fontSize.value / 16
    root.style.setProperty('--usx-font-size-base', `${fontSize.value}px`)
    root.style.setProperty('--usx-font-size-xs', `${Math.round(12 * scale)}px`)
    root.style.setProperty('--usx-font-size-sm', `${Math.round(14 * scale)}px`)
    root.style.setProperty('--usx-font-size-lg', `${Math.round(18 * scale)}px`)
    root.style.setProperty('--usx-font-size-xl', `${Math.round(20 * scale)}px`)
    root.style.setProperty('--usx-font-size-2xl', `${Math.round(24 * scale)}px`)
    root.style.setProperty('--usx-font-size-3xl', `${Math.round(32 * scale)}px`)
    root.style.setProperty('--usx-icon-size-sm', `${Math.max(12, iconSize.value - 4)}px`)
    root.style.setProperty('--usx-icon-size', `${iconSize.value}px`)
    root.style.setProperty('--usx-icon-size-lg', `${iconSize.value + 4}px`)
    root.style.setProperty('--usx-icon-size-2lg', `${iconSize.value + 8}px`)
    root.style.setProperty('--usx-icon-size-xl', `${iconSize.value + 12}px`)
    root.style.setProperty('--usx-font-family-reading', `var(${fontTokenVar[readingFont.value]})`)
    root.style.setProperty('--usx-font-family-ui', `var(${fontTokenVar[fontStyle.value]})`)
    root.style.setProperty('--usx-font-family-code', codeFaceFamily[codeFace.value])
    const resolvedTheme = themeMode.value === 'system'
      ? (globalThis.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
      : themeMode.value
    root.setAttribute('data-theme', resolvedTheme)
    root.setAttribute('data-color-scheme', themeMode.value)
    root.setAttribute('data-theme-pack', 'usx')
    root.setAttribute('data-verbiage-pack', verbiagePack.value)
    root.setAttribute('data-palette', palette.value)
    root.setAttribute('data-font', fontStyle.value)
  }

  watch([fontStyle, fontSize, iconSize, codeFace, palette, themeMode, themePack, verbiagePack, readingFont], applyTheme, { immediate: true })
  globalThis.matchMedia?.('(prefers-color-scheme: dark)').addEventListener?.('change', () => {
    if (themeMode.value === 'system') applyTheme()
  })
  return {
    pending,
    verbiagePack,
    setVerbiagePack,
    readingFont,
    setReadingFont,
    fontStyle,
    fontSize,
    iconSize,
    codeFace,
    palette,
    themeMode,
    themePack,
    setThemePack,
    defaultModel,
    advancedView,
    setAdvancedView,
    kanbanAutoStart,
    setKanbanAutoStart,
    initialized,
    syncError,
    setFontStyle,
    setFontSize,
    stepFontSize,
    setIconSize,
    stepIconSize,
    setCodeFace,
    setPalette,
    setThemeMode,
    setDefaultModel,
    initialize,
    save,
    applyTheme,
  }
}, {
  persist: {
    paths: ['pending', 'verbiagePack', 'readingFont', 'fontStyle', 'fontSize', 'iconSize', 'codeFace', 'palette',
      'themeMode', 'themePack', 'defaultModel', 'advancedView', 'kanbanAutoStart'],
  },
})
