import { ref } from 'vue'

// Saved choice: 'system' | 'light' | 'dark'. The e2e tests read this key.
export const THEME_STORAGE_KEY = 'catalyst-theme'
const MODES = ['system', 'light', 'dark']

const media = typeof window !== 'undefined' && window.matchMedia
  ? window.matchMedia('(prefers-color-scheme: dark)')
  : null

function readSaved() {
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY)
    return MODES.includes(saved) ? saved : 'system'
  } catch {
    // Storage can be blocked (private mode). Fall back to the OS setting.
    return 'system'
  }
}

// Module-level state: every caller shares one theme.
const mode = ref(readSaved())
const resolved = ref('light')

function apply() {
  resolved.value = mode.value === 'system'
    ? (media && media.matches ? 'dark' : 'light')
    : mode.value
  document.documentElement.dataset.theme = resolved.value
}

// 'System' must follow the OS live, not only at startup.
if (media) media.addEventListener('change', () => { if (mode.value === 'system') apply() })

export function initTheme() {
  apply()
}

export function useTheme() {
  const setMode = (next) => {
    if (!MODES.includes(next)) return
    mode.value = next
    try { localStorage.setItem(THEME_STORAGE_KEY, next) } catch { /* storage blocked: keep the in-memory choice */ }
    apply()
  }
  return { mode, resolved, modes: MODES, setMode }
}
