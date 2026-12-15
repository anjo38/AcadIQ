<script setup>
import { computed, ref } from 'vue'
import { apiRequest } from '../api'

const emit = defineEmits(['login-success'])

const admissionNo = ref('')
const password = ref('')
const showPassword = ref(false)
const loading = ref(false)
const error = ref('')

const demoAccounts = [
  { role: 'Student', name: 'Anjo Joyan', adm: '24103', pass: '24103', tone: 'blue' },
  { role: 'Faculty', name: 'Prof. Arun', adm: '10101', pass: '10101', tone: 'teal' },
  { role: 'Administrator', name: 'AMS Admin', adm: '90001', pass: '90001', tone: 'indigo' },
]

const digitCount = computed(() => admissionNo.value.length)
const isValidDigits = computed(() => /^\d{5}$/.test(admissionNo.value))

function sanitizeAdmissionInput(e) {
  admissionNo.value = e.target.value.replace(/\D/g, '').slice(0, 5)
}

async function handleLogin(customAdm = null, customPass = null) {
  error.value = ''
  const adm = (customAdm ?? admissionNo.value).trim()
  const p = customPass ?? password.value
  if (!/^\d{5}$/.test(adm)) {
    error.value = 'Please enter a valid 5-digit Admission Number (e.g. 24103).'
    return
  }
  if (!p) {
    error.value = 'Please enter your password.'
    return
  }

  loading.value = true
  try {
    const { data, latencyMs } = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ admission_no: adm, password: p }),
    })
    emit('login-success', { ...data, latencyMs })
  } catch (err) {
    error.value = err.message || 'Login failed. Please verify your admission number and password.'
  } finally {
    loading.value = false
  }
}

function quickLogin(acc) {
  admissionNo.value = acc.adm
  password.value = acc.pass
  handleLogin(acc.adm, acc.pass)
}
</script>

<template>
  <div class="login-page">
    <div class="bg-orb orb-1" aria-hidden="true"></div>
    <div class="bg-orb orb-2" aria-hidden="true"></div>

    <div class="login-shell">
      <div class="form-panel">
        <div class="accent-bar"></div>

        <div class="form-header">
          <div class="crest-badge">SGC</div>
          <div class="college-tag">St. George's College Aruvithura</div>
          <h2>Sign In to AMS</h2>
          <p class="form-sub">Enter your 5-digit Admission Number and Password</p>
        </div>

        <form @submit.prevent="handleLogin()" class="login-form">
          <div class="field">
            <div class="label-row">
              <label for="admissionNo">5-Digit Admission Number</label>
              <span :class="['digit-pill', { valid: isValidDigits }]">
                {{ digitCount }}/5 digits
              </span>
            </div>
            <div class="input-wrap">
              <svg class="input-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="4" width="18" height="16" rx="3" />
                <circle cx="9" cy="11" r="2" />
                <path d="M14 10h4M14 14h4M7 16c.8-1.5 3.2-1.5 4 0" />
              </svg>
              <input
                id="admissionNo"
                :value="admissionNo"
                type="text"
                inputmode="numeric"
                maxlength="5"
                pattern="\d{5}"
                placeholder="e.g. 24103"
                autocomplete="username"
                @input="sanitizeAdmissionInput"
              />
            </div>
          </div>

          <div class="field">
            <label for="password">Password</label>
            <div class="input-wrap">
              <svg class="input-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="5" y="11" width="14" height="10" rx="2" />
                <path d="M8 11V7a4 4 0 0 1 8 0v4" />
              </svg>
              <input
                id="password"
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                placeholder="Same as 5-digit Admission No."
                autocomplete="current-password"
              />
              <button
                type="button"
                class="eye-btn"
                :aria-label="showPassword ? 'Hide password' : 'Show password'"
                @click="showPassword = !showPassword"
              >
                <svg v-if="!showPassword" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7Z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
                <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M9.9 4.2A10.5 10.5 0 0 1 12 4c6.4 0 10 8 10 8a17.6 17.6 0 0 1-3.2 4.4M6.6 6.6A17.7 17.7 0 0 0 2 12s3.6 8 10 8a9.8 9.8 0 0 0 5.4-1.6" />
                  <path d="m2 2 20 20" />
                </svg>
              </button>
            </div>
          </div>

          <div v-if="error" class="error-box" role="alert">{{ error }}</div>

          <button type="submit" class="submit-btn" :disabled="loading">
            <span v-if="loading" class="spinner"></span>
            <span>{{ loading ? 'Signing in...' : 'Login to Dashboard' }}</span>
          </button>
        </form>

        <div class="demo-section">
          <div class="demo-title">Quick Demo Login</div>
          <div class="demo-grid">
            <button
              v-for="acc in demoAccounts"
              :key="acc.adm"
              type="button"
              :class="['demo-card', acc.tone]"
              :disabled="loading"
              @click="quickLogin(acc)"
            >
              <span class="demo-role">{{ acc.role }}</span>
              <span class="demo-name">{{ acc.name }}</span>
              <span class="demo-code">{{ acc.adm }}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  overflow-x: hidden;
  width: 100%;
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: clamp(16px, 4vw, 32px);
  background:
    radial-gradient(circle at 15% 15%, #dbeafe 0%, transparent 45%),
    radial-gradient(circle at 85% 85%, #e0e7ff 0%, transparent 45%),
    linear-gradient(145deg, #f8fafc 0%, #eff6ff 50%, #e2e8f0 100%);
}

.bg-orb {
  position: fixed;
  border-radius: 50%;
  filter: blur(70px);
  opacity: 0.45;
  pointer-events: none;
  z-index: 0;
}

.orb-1 {
  width: 320px;
  height: 320px;
  background: #60a5fa;
  top: -80px;
  left: -60px;
}

.orb-2 {
  width: 300px;
  height: 300px;
  background: #818cf8;
  bottom: -80px;
  right: -60px;
}

.login-shell {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 440px;
  margin: 0 auto;
}

.form-panel {
  position: relative;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(16px);
  border: 1px solid rgba(255, 255, 255, 0.9);
  border-radius: 20px;
  box-shadow:
    0 4px 6px rgba(15, 23, 42, 0.04),
    0 20px 45px rgba(30, 58, 138, 0.12);
  padding: 34px 30px 28px;
}

.accent-bar {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, #1e3a8a, #2563eb, #0ea5e9);
}

.form-header {
  text-align: center;
  margin-bottom: 22px;
}

.crest-badge {
  width: 48px;
  height: 48px;
  margin: 0 auto 10px;
  border-radius: 14px;
  background: linear-gradient(135deg, #1e3a8a, #2563eb);
  color: #ffffff;
  font-weight: 800;
  font-size: 13px;
  letter-spacing: 0.06em;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 18px rgba(37, 99, 235, 0.25);
}

.college-tag {
  display: inline-block;
  padding: 7px 18px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1e3a8a;
  font-size: 16px;
  font-weight: 800;
  letter-spacing: -0.01em;
  border-radius: 999px;
  margin-bottom: 12px;
}

.form-panel h2 {
  margin: 0 0 4px;
  font-size: 21px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: #0f172a;
}

.form-sub {
  margin: 0;
  font-size: 13.5px;
  color: var(--text-muted);
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.field label {
  font-size: 13px;
  font-weight: 600;
  color: #334155;
}

.digit-pill {
  font-size: 11px;
  font-weight: 700;
  color: #64748b;
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 999px;
  transition: all 0.15s ease;
}

.digit-pill.valid {
  color: #15803d;
  background: #dcfce7;
}

.input-wrap {
  position: relative;
  display: flex;
  align-items: center;
}

.input-icon {
  position: absolute;
  left: 12px;
  width: 18px;
  height: 18px;
  color: #94a3b8;
  pointer-events: none;
  transition: color 0.15s ease;
}

.input-wrap input {
  width: 100%;
  padding: 11px 40px 11px 38px;
  border: 1.5px solid #cbd5e1;
  border-radius: 12px;
  font-size: 14.5px;
  color: #0f172a;
  background: #ffffff;
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.input-wrap input:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.12);
}

.input-wrap:focus-within .input-icon {
  color: #2563eb;
}

.eye-btn {
  position: absolute;
  right: 10px;
  background: transparent;
  border: none;
  padding: 4px;
  cursor: pointer;
  color: #64748b;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
}

.eye-btn:hover {
  color: #0f172a;
  background: #f1f5f9;
}

.eye-btn svg {
  width: 18px;
  height: 18px;
}

.error-box {
  background: var(--danger-bg);
  border: 1px solid #fecaca;
  color: var(--danger);
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 500;
}

.submit-btn {
  width: 100%;
  padding: 12px 16px;
  margin-top: 2px;
  border: none;
  border-radius: 12px;
  background: linear-gradient(135deg, #1e3a8a, #2563eb);
  color: #ffffff;
  font-size: 14.5px;
  font-weight: 700;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.25);
  transition: transform 0.12s ease, box-shadow 0.15s ease, opacity 0.15s ease;
}

.submit-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 12px 24px rgba(37, 99, 235, 0.32);
}

.submit-btn:active:not(:disabled) {
  transform: translateY(0);
}

.submit-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.4);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.demo-section {
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid #e2e8f0;
}

.demo-title {
  text-align: center;
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-muted);
  margin-bottom: 10px;
}

.demo-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.demo-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 10px 8px;
  background: #f8fafc;
  border: 1.5px solid #e2e8f0;
  border-radius: 12px;
  cursor: pointer;
  transition: transform 0.12s ease, border-color 0.15s ease, background 0.15s ease;
}

.demo-card:hover:not(:disabled) {
  transform: translateY(-1px);
  border-color: #2563eb;
  background: #eff6ff;
}

.demo-card:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.demo-role {
  font-size: 12px;
  font-weight: 800;
  color: #0f172a;
}

.demo-name {
  font-size: 11px;
  color: #64748b;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 100%;
}

.demo-code {
  margin-top: 2px;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
  background: #dbeafe;
  color: #1e3a8a;
}

.demo-card.teal .demo-code {
  background: #ccfbf1;
  color: #0f766e;
}

.demo-card.indigo .demo-code {
  background: #e0e7ff;
  color: #3730a3;
}

@media (max-width: 480px) {
  .form-panel {
    padding: 28px 18px 22px;
    border-radius: 16px;
  }

  .form-panel h2 {
    font-size: 20px;
  }

  .demo-grid {
    grid-template-columns: 1fr;
  }

  .demo-card {
    flex-direction: row;
    justify-content: space-between;
    padding: 10px 12px;
  }
}
</style>
