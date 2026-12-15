<script setup>
defineProps({
  user: { type: Object, required: true },
  lastLatencyMs: { type: Number, default: null },
  loggingOut: { type: Boolean, default: false },
})

defineEmits(['logout'])
</script>

<template>
  <header class="navbar">
    <div class="nav-left">
      <div class="logo-mark">AI</div>
      <div>
        <div class="nav-title">AI Agent AMS</div>
        <div class="nav-sub">St. George's College Aruvithura • BCA</div>
      </div>
    </div>

    <div class="nav-right">
      <span v-if="lastLatencyMs !== null" class="latency-pill" title="Backend API response time">
        ⚡ {{ lastLatencyMs }} ms API
      </span>

      <div class="user-chip">
        <div class="user-meta">
          <span class="user-name">{{ user.full_name }}</span>
          <span class="user-sub">
            Adm No: {{ user.admission_no }}
            {{ user.register_no ? ` • ${user.register_no}` : '' }} • {{ user.role.toUpperCase() }}
          </span>
        </div>
      </div>

      <button
        type="button"
        class="btn btn-danger-outline logout-btn"
        :disabled="loggingOut"
        @click="$emit('logout')"
      >
        {{ loggingOut ? 'Logging out...' : 'Logout' }}
      </button>
    </div>
  </header>
</template>

<style scoped>
.navbar {
  position: sticky;
  top: 0;
  z-index: 20;
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--border);
  padding: 12px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-mark {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: linear-gradient(135deg, #1e3a8a, #2563eb);
  color: #fff;
  font-weight: 800;
  font-size: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.nav-title {
  font-weight: 800;
  font-size: 16px;
  line-height: 1.2;
}

.nav-sub {
  font-size: 12px;
  color: var(--text-muted);
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.latency-pill {
  background: var(--safe-bg);
  color: var(--safe);
  font-size: 12px;
  font-weight: 700;
  padding: 5px 10px;
  border-radius: 999px;
}

.user-chip {
  padding: 5px 12px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 10px;
}

.user-meta {
  display: flex;
  flex-direction: column;
}

.user-name {
  font-size: 13px;
  font-weight: 700;
}

.user-sub {
  font-size: 11px;
  color: var(--text-muted);
}

.logout-btn {
  padding: 8px 14px;
  font-size: 13px;
}
</style>
