<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else>
      <div v-if="error" class="error">{{ error }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget') }}: {{ money(budget) }}</h3>
        </div>
        <div class="slider-row">
          <label for="budget-slider" class="slider-label">{{ t('restocking.budgetSlider') }}</label>
          <input
            id="budget-slider"
            class="budget-slider"
            type="range"
            min="0"
            :max="sliderMax"
            :step="STEP"
            :value="budget"
            @input="budget = Number($event.target.value)"
            @change="loadRecommendations"
          />
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ money(rec.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ money(rec.remaining_budget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemCount') }}</div>
          <div class="stat-value">{{ rec.items.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="rec.items.length === 0">
                <td colspan="7">{{ t('restocking.noItems') }}</td>
              </tr>
              <tr v-for="item in rec.items" :key="item.item_sku">
                <td>{{ item.item_sku }}</td>
                <td>{{ item.item_name }}</td>
                <td>
                  <span :class="['badge', trendClass[item.trend] || 'info']">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.quantity }}</td>
                <td>{{ money(item.unit_cost) }}</td>
                <td>{{ money(item.line_total) }}</td>
                <td>{{ item.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="order-actions">
        <button class="place-order" :disabled="rec.items.length === 0 || submitting || rec.budget !== budget" @click="placeOrder">
          {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
        </button>
        <span v-if="placed" class="confirmation" role="status">
          {{ t('restocking.orderPlaced', { id: placed.id, date: placed.expected_delivery }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </span>
        <span v-if="orderError" class="order-error" role="alert">{{ orderError }}</span>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { formatCurrencyWithDecimals } from '../utils/currency'
import { useI18n } from '../composables/useI18n'

const STEP = 50

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()
    const loading = ref(true)
    const error = ref(null)
    const budget = ref(0)
    const maxBudget = ref(0)
    // Round the slider max up to the step. A range input snaps to min + n * step,
    // so an unrounded max (such as 9848.98) would make the full budget unreachable.
    const sliderMax = computed(() => Math.ceil(maxBudget.value / STEP) * STEP)
    const rec = ref({ budget: 0, total_cost: 0, remaining_budget: 0, items: [] })
    let requestId = 0
    const submitting = ref(false)
    const placed = ref(null)
    const orderError = ref(null)
    const trendClass = { increasing: 'danger', stable: 'info', decreasing: 'success' }

    // Show cents: unit costs such as $8.75 must not round to whole dollars.
    const money = (v) => formatCurrencyWithDecimals(v || 0, currentCurrency.value, 2)

    // Returns true on success. Only the newest request may update the page, so a
    // slow earlier response cannot overwrite the result for the current budget.
    const loadRecommendations = async () => {
      const id = ++requestId
      try {
        const result = await api.getRestockRecommendations(budget.value)
        if (id !== requestId) return false
        error.value = null
        rec.value = result
        maxBudget.value = result.max_budget
        return true
      } catch (err) {
        if (id === requestId) error.value = err.response?.data?.detail || err.message
        return false
      }
    }

    const placeOrder = async () => {
      submitting.value = true
      placed.value = null
      orderError.value = null
      try {
        placed.value = await api.createRestockOrder(budget.value)
      } catch (err) {
        orderError.value = err.response?.data?.detail || t('restocking.orderFailed')
      } finally {
        submitting.value = false
      }
    }

    onMounted(async () => {
      // Budget 0 first only to learn max_budget; then default the slider to half of it.
      if (await loadRecommendations()) {
        budget.value = Math.round(maxBudget.value / 2 / STEP) * STEP
        await loadRecommendations()
      }
      loading.value = false
    })

    return { t, STEP, loading, error, budget, maxBudget, sliderMax, rec, submitting, placed, orderError, trendClass, money, loadRecommendations, placeOrder }
  }
}
</script>

<style scoped>
.slider-row {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding: 0 1.5rem 1.5rem;
}

.slider-label {
  font-size: 0.875rem;
  color: var(--text-muted);
}

.budget-slider {
  width: 100%;
}

.order-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-top: 1rem;
}

.place-order {
  padding: 0.625rem 1.25rem;
  background: var(--bg-inverse);
  color: var(--text-on-accent);
  border: none;
  border-radius: 6px;
  font-weight: 500;
  cursor: pointer;
}

.place-order:disabled {
  background: var(--text-faint);
  cursor: not-allowed;
}

.confirmation {
  color: var(--success-text);
}

.order-error {
  color: var(--danger-text);
}
</style>
