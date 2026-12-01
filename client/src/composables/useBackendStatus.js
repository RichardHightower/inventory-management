import { ref } from 'vue'
import axios from 'axios'
import { API_BASE_URL } from '../api'

// True after any request fails with no HTTP response (connection refused,
// DNS, CORS/CSP block). A 4xx/5xx means the backend is up, so it does not count.
const backendDown = ref(false)
// App.vue keys <router-view> on this, so a successful Retry remounts the
// current view and its onMounted loader fetches again.
const retryKey = ref(0)
const retrying = ref(false)

axios.interceptors.response.use(
  (response) => {
    backendDown.value = false
    return response
  },
  (error) => {
    if (!error.response) backendDown.value = true
    return Promise.reject(error)
  }
)

export function useBackendStatus() {
  const retry = async () => {
    retrying.value = true
    try {
      // The interceptor clears backendDown on success.
      await axios.get(`${API_BASE_URL}/inventory`)
      retryKey.value++
    } catch {
      // Still down. The interceptor keeps backendDown true.
    } finally {
      retrying.value = false
    }
  }
  return { backendDown, retrying, retryKey, retry, apiBaseUrl: API_BASE_URL }
}
