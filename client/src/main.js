import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import Dashboard from './views/Dashboard.vue'
import Inventory from './views/Inventory.vue'
import Orders from './views/Orders.vue'
import Demand from './views/Demand.vue'
import Spending from './views/Spending.vue'
import Restocking from './views/Restocking.vue'
import Reports from './views/Reports.vue'
import './theme.css'
import { initTheme } from './composables/useTheme'

// Tauri 2 injects __TAURI_INTERNALS__ into its webview only. The class turns on
// the desktop styles in theme.css and App.vue; the web build never gets it.
if (window.__TAURI_INTERNALS__) document.documentElement.classList.add('desktop')
initTheme()

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Dashboard },
    { path: '/inventory', component: Inventory },
    { path: '/orders', component: Orders },
    { path: '/demand', component: Demand },
    { path: '/restocking', component: Restocking },
    { path: '/spending', component: Spending },
    { path: '/reports', component: Reports }
  ]
})

const app = createApp(App)
app.use(router)
app.mount('#app')
