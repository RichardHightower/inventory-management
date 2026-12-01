<template>
  <div class="app">
    <!-- data-tauri-drag-region: only the element itself drags, so links and buttons stay clickable -->
    <header class="top-nav" data-tauri-drag-region>
      <div class="nav-container" data-tauri-drag-region>
        <div class="logo">
          <h1>{{ t('nav.companyName') }}</h1>
          <span class="subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <nav class="nav-tabs">
          <router-link to="/" data-testid="nav-overview" :class="{ active: $route.path === '/' }">
            {{ t('nav.overview') }}
          </router-link>
          <router-link to="/inventory" data-testid="nav-inventory" :class="{ active: $route.path === '/inventory' }">
            {{ t('nav.inventory') }}
          </router-link>
          <router-link to="/orders" data-testid="nav-orders" :class="{ active: $route.path === '/orders' }">
            {{ t('nav.orders') }}
          </router-link>
          <router-link to="/spending" data-testid="nav-finance" :class="{ active: $route.path === '/spending' }">
            {{ t('nav.finance') }}
          </router-link>
          <router-link to="/demand" data-testid="nav-demand" :class="{ active: $route.path === '/demand' }">
            {{ t('nav.demandForecast') }}
          </router-link>
          <router-link to="/restocking" data-testid="nav-restocking" :class="{ active: $route.path === '/restocking' }">
            {{ t('nav.restocking') }}
          </router-link>
          <router-link to="/reports" data-testid="nav-reports" :class="{ active: $route.path === '/reports' }">
            {{ t('nav.reports') }}
          </router-link>
        </nav>
        <div class="theme-toggle" role="group" :aria-label="t('theme.label')" data-testid="theme-toggle">
          <button
            v-for="m in themeModes"
            :key="m"
            type="button"
            :data-testid="'theme-' + m"
            :aria-pressed="themeMode === m ? 'true' : 'false'"
            :class="{ active: themeMode === m }"
            @click="setThemeMode(m)"
          >
            {{ t('theme.' + m) }}
          </button>
        </div>
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </header>
    <FilterBar />
    <main class="main-content">
      <div v-if="backendDown" class="backend-error" role="alert" data-testid="backend-error">
        <div class="backend-error-text">
          <strong>{{ t('backend.unreachable', { url: apiBaseUrl }) }}</strong>
          <span>{{ t('backend.startHint') }} <code>cd server &amp;&amp; uv run python main.py</code></span>
        </div>
        <button
          type="button"
          class="backend-retry"
          data-testid="backend-retry"
          :disabled="retrying"
          :aria-busy="retrying ? 'true' : 'false'"
          @click="retry"
        >
          {{ retrying ? t('backend.retrying') : t('backend.retry') }}
        </button>
      </div>
      <!-- retryKey changes after a successful retry, which remounts the view so it loads again -->
      <router-view :key="retryKey" />
    </main>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, computed } from 'vue'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import { useTheme } from './composables/useTheme'
import { useBackendStatus } from './composables/useBackendStatus'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const { mode: themeMode, modes: themeModes, setMode: setThemeMode } = useTheme()
    const { backendDown, retrying, retryKey, retry, apiBaseUrl } = useBackendStatus()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      themeMode,
      themeModes,
      setThemeMode,
      backendDown,
      retrying,
      retryKey,
      retry,
      apiBaseUrl,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--bg-app);
  color: var(--text-primary);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.top-nav {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-container {
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  padding: 0 2rem;
  height: 70px;
}

.nav-container > .nav-tabs {
  margin-left: auto;
  margin-right: 1rem;
}

.nav-container > .language-switcher {
  margin-right: 1rem;
}

.logo {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}

.logo h1 {
  font-size: 1.375rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.025em;
}

.subtitle {
  font-size: 0.813rem;
  color: var(--text-muted);
  font-weight: 400;
  padding-left: 0.75rem;
  border-left: 1px solid var(--border);
}

.nav-tabs {
  display: flex;
  gap: 0.25rem;
}

.nav-tabs a {
  padding: 0.625rem 1.25rem;
  color: var(--text-muted);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.938rem;
  border-radius: 6px;
  transition: all 0.2s ease;
  position: relative;
}

.nav-tabs a:hover {
  color: var(--text-primary);
  background: var(--bg-hover);
}

.nav-tabs a.active {
  color: var(--accent);
  background: var(--accent-soft);
}

.nav-tabs a.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 0;
  right: 0;
  height: 2px;
  background: var(--accent);
}

.main-content {
  flex: 1;
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  padding: 1.5rem 2rem;
}

.page-header {
  margin-bottom: 1.5rem;
}

.page-header h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 0.375rem;
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--text-muted);
  font-size: 0.938rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: var(--bg-surface);
  padding: 1.25rem;
  border-radius: 10px;
  border: 1px solid var(--border);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: var(--border-strong);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: var(--warning);
}

.stat-card.success .stat-value {
  color: var(--success);
}

.stat-card.danger .stat-value {
  color: var(--danger);
}

.stat-card.info .stat-value {
  color: var(--accent);
}

.card {
  background: var(--bg-surface);
  border-radius: 10px;
  padding: 1.25rem;
  border: 1px solid var(--border);
  margin-bottom: 1.25rem;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.875rem;
  border-bottom: 1px solid var(--border);
}

.card-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--bg-subtle);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

th {
  text-align: left;
  padding: 0.5rem 0.75rem;
  font-weight: 600;
  color: var(--text-secondary);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: 0.5rem 0.75rem;
  border-top: 1px solid var(--border-subtle);
  color: var(--text-body);
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--bg-app);
}

.badge {
  display: inline-block;
  padding: 0.313rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: var(--success-soft);
  color: var(--success-text);
}

.badge.warning {
  background: var(--warning-soft);
  color: var(--warning-text);
}

.badge.danger {
  background: var(--danger-soft);
  color: var(--danger-text);
}

.badge.info {
  background: var(--accent-soft-strong);
  color: var(--accent-text);
}

.badge.increasing {
  background: var(--success-soft);
  color: var(--success-text);
}

.badge.decreasing {
  background: var(--danger-soft);
  color: var(--danger-text);
}

.badge.stable {
  background: var(--info-soft);
  color: var(--info-text);
}

.badge.high {
  background: var(--danger-soft);
  color: var(--danger-text);
}

.badge.medium {
  background: var(--warning-soft);
  color: var(--warning-text);
}

.badge.low {
  background: var(--accent-soft-strong);
  color: var(--accent-text);
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--text-muted);
  font-size: 0.938rem;
}

.error {
  background: var(--danger-softer);
  border: 1px solid var(--danger-soft);
  color: var(--danger-text);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}

/* The theme toggle adds width to the header: keep one line and drop the subtitle on narrower windows */
.logo,
.nav-tabs {
  flex-shrink: 0;
  white-space: nowrap;
}

.nav-tabs a {
  padding-left: 0.875rem;
  padding-right: 0.875rem;
}

@media (max-width: 1699px) {
  .subtitle {
    display: none;
  }
}

/* Theme toggle: segmented control */
.theme-toggle {
  display: inline-flex;
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  overflow: hidden;
  margin-right: 1rem;
  flex-shrink: 0;
}

.theme-toggle button {
  padding: 0.3rem 0.65rem;
  font-size: 0.75rem;
  font-weight: 500;
  font-family: inherit;
  color: var(--text-muted);
  background: var(--bg-surface);
  border: none;
  border-left: 1px solid var(--border-strong);
  cursor: pointer;
}

.theme-toggle button:first-child {
  border-left: none;
}

.theme-toggle button:hover {
  color: var(--text-primary);
  background: var(--bg-hover);
}

.theme-toggle button.active {
  color: var(--accent);
  background: var(--accent-soft);
  font-weight: 600;
}

/* Backend-down panel */
.backend-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  background: var(--danger-softer);
  border: 1px solid var(--danger-soft);
  color: var(--danger-text);
  padding: 0.875rem 1rem;
  border-radius: 8px;
  margin-bottom: 1.25rem;
  font-size: 0.875rem;
}

.backend-error-text {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.backend-error code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  background: var(--danger-soft);
  padding: 0.1rem 0.4rem;
  border-radius: 4px;
  -webkit-user-select: text;
  user-select: text;
}

.backend-retry {
  flex-shrink: 0;
  padding: 0.4rem 1rem;
  font-size: 0.813rem;
  font-weight: 600;
  font-family: inherit;
  color: var(--text-on-accent);
  background: var(--danger-solid);
  border: none;
  border-radius: 6px;
  cursor: pointer;
}

.backend-retry:disabled {
  opacity: 0.6;
  cursor: progress;
}

/* ---- Desktop (Tauri) only. The web build never gets html.desktop. ---- */
html.desktop .app {
  height: 100vh;
  min-height: 0;
  overflow: hidden;
}

/* The header is the macOS overlay title bar; 80px on the left clears the traffic lights. */
html.desktop .top-nav {
  position: static;
  flex-shrink: 0;
  box-shadow: none;
}

html.desktop .nav-container {
  max-width: none;
  margin: 0;
  height: 52px;
  padding: 0 1rem 0 80px;
}

html.desktop .logo h1 {
  font-size: 0.938rem;
  letter-spacing: -0.01em;
}

html.desktop .subtitle {
  display: none;
}

/* Tabs: native segmented group, no underline bar */
html.desktop .nav-container > .nav-tabs {
  margin-left: auto;
  margin-right: 0.75rem;
  gap: 2px;
  padding: 2px;
  background: var(--bg-hover);
  border-radius: 8px;
}

html.desktop .nav-tabs a {
  padding: 0.25rem 0.75rem;
  font-size: 0.813rem;
  border-radius: 6px;
}

html.desktop .nav-tabs a:hover {
  background: transparent;
  color: var(--text-primary);
}

html.desktop .nav-tabs a.active {
  background: var(--bg-surface);
  color: var(--text-primary);
  box-shadow: var(--shadow-sm);
}

html.desktop .nav-tabs a.active::after {
  display: none;
}

html.desktop .nav-container > .language-switcher,
html.desktop .theme-toggle {
  margin-right: 0.5rem;
}

html.desktop .main-content {
  max-width: none;
  margin: 0;
  padding: 1rem 1.25rem;
  min-height: 0;
  overflow-y: auto;
}

html.desktop .page-header {
  margin-bottom: 1rem;
}

html.desktop .page-header h2 {
  font-size: 1.375rem;
}

html.desktop .filters-bar {
  position: static;
  flex-shrink: 0;
  padding: 0.375rem 0;
}

html.desktop .filters-container {
  max-width: none;
  margin: 0;
  padding: 0 1.25rem;
}

html.desktop button,
html.desktop select {
  font-family: var(--font-ui);
  font-size: 13px;
  border-radius: 6px;
}

html.desktop {
  accent-color: var(--accent);
}

html.desktop .theme-toggle button {
  font-size: 12px;
  border-radius: 0;
}

html.desktop .stat-card,
html.desktop .card {
  padding: 1rem;
}
</style>
