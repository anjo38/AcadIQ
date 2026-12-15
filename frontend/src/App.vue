<script setup>
import { onMounted, ref } from 'vue'
import { apiRequest, clearAuth, getSavedAuth, saveAuth } from './api'
import AdminDashboard from './components/AdminDashboard.vue'
import AiAgentPanel from './components/AiAgentPanel.vue'
import FacultyDashboard from './components/FacultyDashboard.vue'
import Navbar from './components/Navbar.vue'
import StudentDashboard from './components/StudentDashboard.vue'
import LoginView from './views/LoginView.vue'

const currentUser = ref(null)
const lastLatencyMs = ref(null)
const checkingSession = ref(true)
const loggingOut = ref(false)

onMounted(async () => {
  const { token } = getSavedAuth()
  if (!token) {
    checkingSession.value = false
    return
  }
  try {
    const { data, latencyMs } = await apiRequest('/api/auth/me')
    currentUser.value = data.user
    lastLatencyMs.value = latencyMs
  } catch {
    clearAuth()
    currentUser.value = null
  } finally {
    checkingSession.value = false
  }
})

function handleLoginSuccess({ access_token, user, latencyMs }) {
  saveAuth(access_token, user)
  currentUser.value = user
  lastLatencyMs.value = latencyMs
}

async function handleLogout() {
  loggingOut.value = true
  try {
    await apiRequest('/api/auth/logout', { method: 'POST' })
  } catch {
    // Even if token already expired, clear local auth state
  } finally {
    clearAuth()
    currentUser.value = null
    lastLatencyMs.value = null
    loggingOut.value = false
  }
}

function updateLatency(ms) {
  lastLatencyMs.value = ms
}
</script>

<template>
  <div v-if="checkingSession" class="boot-screen">Loading AI Academic Management System...</div>

  <LoginView v-else-if="!currentUser" @login-success="handleLoginSuccess" />

  <div v-else class="app-shell">
    <Navbar
      :user="currentUser"
      :last-latency-ms="lastLatencyMs"
      :logging-out="loggingOut"
      @logout="handleLogout"
    />

    <main class="main-layout">
      <section class="workspace-pane">
        <StudentDashboard
          v-if="currentUser.role === 'student'"
          @latency="updateLatency"
        />
        <FacultyDashboard
          v-else-if="currentUser.role === 'faculty'"
          @latency="updateLatency"
        />
        <AdminDashboard
          v-else
          @latency="updateLatency"
        />
      </section>

      <AiAgentPanel @latency="updateLatency" />
    </main>
  </div>
</template>

<style scoped>
.boot-screen {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  color: var(--text-muted);
}

.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-layout {
  width: 100%;
  max-width: 1440px;
  margin: 0 auto;
  padding: 20px 24px 36px;
  display: grid;
  grid-template-columns: 1.55fr 0.95fr;
  gap: 20px;
  align-items: start;
}

@media (max-width: 1080px) {
  .main-layout {
    grid-template-columns: 1fr;
  }
}
</style>
