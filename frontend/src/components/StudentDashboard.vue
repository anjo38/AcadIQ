<script setup>
import { computed, onMounted, ref } from 'vue'
import { apiRequest, downloadPdfReport } from '../api'

const emit = defineEmits(['latency'])

const loading = ref(true)
const error = ref('')
const dashboard = ref(null)
const activeTab = ref('attendance')
const logFilterSubject = ref('all')

// Interactive What-if Simulator state
const simSubjectCode = ref('')
const simAttendFuture = ref(5)
const simMissFuture = ref(0)

async function loadDashboard() {
  loading.value = true
  error.value = ''
  try {
    const { data, latencyMs } = await apiRequest('/api/student/dashboard')
    dashboard.value = data
    emit('latency', latencyMs)
    if (data.attendance.subjects.length && !simSubjectCode.value) {
      const atRisk = data.attendance.subjects.find((s) => s.percentage < 75)
      simSubjectCode.value = atRisk ? atRisk.code : data.attendance.subjects[0].code
    }
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(loadDashboard)

const selectedSimSubject = computed(() => {
  if (!dashboard.value) return null
  return (
    dashboard.value.attendance.subjects.find((s) => s.code === simSubjectCode.value) ||
    dashboard.value.attendance.subjects[0]
  )
})

const simulatedPercentage = computed(() => {
  const s = selectedSimSubject.value
  if (!s) return 0
  const newAtt = s.attended + Number(simAttendFuture.value || 0)
  const newTot = s.total + Number(simAttendFuture.value || 0) + Number(simMissFuture.value || 0)
  return newTot > 0 ? ((newAtt / newTot) * 100).toFixed(2) : '0.00'
})

const filteredLogs = computed(() => {
  if (!dashboard.value) return []
  if (logFilterSubject.value === 'all') return dashboard.value.recent_logs
  return dashboard.value.recent_logs.filter((l) => l.subject_code === logFilterSubject.value)
})

function statusBadgeClass(status) {
  if (status === 'Safe' || status === 'Low Risk') return 'badge-safe'
  if (status === 'Borderline' || status === 'Moderate Risk') return 'badge-warn'
  return 'badge-danger'
}

function barColor(pct) {
  if (pct >= 80) return '#16a34a'
  if (pct >= 75) return '#d97706'
  return '#dc2626'
}

async function handlePdf() {
  try {
    await downloadPdfReport()
  } catch (err) {
    alert(err.message)
  }
}
</script>

<template>
  <div class="dashboard-col">
    <div v-if="loading" class="card">Loading your academic dashboard...</div>
    <div v-else-if="error" class="card error-state">{{ error }}</div>

    <template v-else-if="dashboard">
      <!-- Top KPI Summary -->
      <div class="grid-kpi">
        <div class="card kpi-card">
          <div class="kpi-label">Overall Attendance</div>
          <div class="kpi-value">{{ dashboard.attendance.overall.percentage }}%</div>
          <div class="kpi-foot">
            <span>{{ dashboard.attendance.overall.attended }} / {{ dashboard.attendance.overall.total }} classes</span>
            <span :class="['badge', statusBadgeClass(dashboard.attendance.overall.status)]">
              {{ dashboard.attendance.overall.status }}
            </span>
          </div>
        </div>

        <div class="card kpi-card">
          <div class="kpi-label">Subjects Below 75%</div>
          <div class="kpi-value">{{ dashboard.attendance.at_risk_subjects_count }}</div>
          <div class="kpi-foot">
            <span>Out of {{ dashboard.attendance.subjects.length }} subjects</span>
            <span class="badge badge-info">75% Rule</span>
          </div>
        </div>

        <div class="card kpi-card">
          <div class="kpi-label">ML Risk Classification</div>
          <div class="kpi-value kpi-sm">{{ dashboard.ml_insights.overall.risk_level }}</div>
          <div class="kpi-foot">
            <span>High risk prob: {{ dashboard.ml_insights.overall.risk_probabilities.high }}%</span>
            <span :class="['badge', statusBadgeClass(dashboard.ml_insights.overall.risk_level)]">
              RandomForest
            </span>
          </div>
        </div>

        <div class="card kpi-card">
          <div class="kpi-label">DL Projected Final Score</div>
          <div class="kpi-value">
            {{ dashboard.ml_insights.overall.predicted_final_percentage }}%
          </div>
          <div class="kpi-foot">
            <span>Est. SGPA: <strong>{{ dashboard.ml_insights.overall.predicted_sgpa }}</strong></span>
            <span class="badge badge-info">MLP Neural Net</span>
          </div>
        </div>
      </div>

      <!-- Toolbar & Tabs -->
      <div class="toolbar">
        <div class="tabs">
          <button
            :class="['tab-btn', { active: activeTab === 'attendance' }]"
            @click="activeTab = 'attendance'"
          >
            Attendance &amp; 75% Predictor
          </button>
          <button
            :class="['tab-btn', { active: activeTab === 'logs' }]"
            @click="activeTab = 'logs'"
          >
            Date-wise Logs
          </button>
          <button
            :class="['tab-btn', { active: activeTab === 'ml' }]"
            @click="activeTab = 'ml'"
          >
            ML &amp; Deep Learning Risk
          </button>
        </div>

        <div class="actions">
          <button type="button" class="btn btn-secondary" @click="loadDashboard">Refresh</button>
          <button type="button" class="btn btn-primary" @click="handlePdf">
            Export PDF Report
          </button>
        </div>
      </div>

      <!-- Tab 1: Subject-wise Attendance + 75% Predictor -->
      <template v-if="activeTab === 'attendance'">
        <div class="card">
          <div class="section-head">
            <div>
              <h3>Subject-wise Attendance &amp; 75% Predictor</h3>
              <p class="muted">{{ dashboard.attendance.overall.guidance }}</p>
            </div>
          </div>

          <div class="subject-grid">
            <div v-for="s in dashboard.attendance.subjects" :key="s.code" class="subject-card">
              <div class="subj-top">
                <div>
                  <span class="subj-code">{{ s.code }}</span>
                  <h4>{{ s.name }}</h4>
                  <div class="subj-fac">{{ s.faculty_name }}</div>
                </div>
                <span :class="['badge', statusBadgeClass(s.status)]">{{ s.status }}</span>
              </div>

              <div class="subj-stats">
                <strong>{{ s.percentage }}%</strong>
                <span>{{ s.attended }} / {{ s.total }} classes</span>
              </div>

              <div class="progress-track">
                <div
                  class="progress-fill"
                  :style="{ width: `${Math.min(100, s.percentage)}%`, background: barColor(s.percentage) }"
                ></div>
              </div>

              <div class="predictor-box">
                <span v-if="s.classes_needed_for_75 > 0" class="need-text">
                  Attend next <strong>{{ s.classes_needed_for_75 }}</strong> consecutive class(es) for 75%
                </span>
                <span v-else class="safe-text">
                  Safe buffer: can miss <strong>{{ s.safe_classes_can_miss }}</strong> class(es)
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- Interactive What-If Attendance Simulator -->
        <div v-if="selectedSimSubject" class="card sim-card">
          <h3>Interactive "What-If" 75% Attendance Simulator</h3>
          <div class="sim-grid">
            <div>
              <label>Select Subject</label>
              <select v-model="simSubjectCode" class="sim-select">
                <option v-for="s in dashboard.attendance.subjects" :key="s.code" :value="s.code">
                  {{ s.code }} - {{ s.name }} ({{ s.percentage }}%)
                </option>
              </select>
            </div>
            <div>
              <label>Attend Next Classes: <strong>{{ simAttendFuture }}</strong></label>
              <input v-model.number="simAttendFuture" type="range" min="0" max="20" class="slider" />
            </div>
            <div>
              <label>Miss Next Classes: <strong>{{ simMissFuture }}</strong></label>
              <input v-model.number="simMissFuture" type="range" min="0" max="10" class="slider" />
            </div>
            <div class="sim-result">
              <span class="sim-label">Projected %</span>
              <span
                class="sim-pct"
                :style="{ color: Number(simulatedPercentage) >= 75 ? '#15803d' : '#b91c1c' }"
              >
                {{ simulatedPercentage }}%
              </span>
            </div>
          </div>
        </div>
      </template>

      <!-- Tab 2: Date-wise Logs -->
      <div v-else-if="activeTab === 'logs'" class="card">
        <div class="section-head">
          <h3>Recent Attendance History</h3>
          <select v-model="logFilterSubject" class="filter-select">
            <option value="all">All Subjects</option>
            <option v-for="s in dashboard.attendance.subjects" :key="s.code" :value="s.code">
              {{ s.code }} - {{ s.name }}
            </option>
          </select>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Hour</th>
                <th>Subject</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="log in filteredLogs" :key="log.id">
                <td>{{ log.date }}</td>
                <td>Hour {{ log.hour_slot }}</td>
                <td>{{ log.subject_code }} — {{ log.subject_name }}</td>
                <td>
                  <span :class="['badge', log.status === 'present' ? 'badge-safe' : 'badge-danger']">
                    {{ log.status.toUpperCase() }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Tab 3: ML & Deep Learning Analytics -->
      <div v-else-if="activeTab === 'ml'" class="card">
        <h3>Machine Learning &amp; Deep Learning Performance Predictions</h3>
        <p class="muted">
          Models active: {{ dashboard.ml_insights.model_metadata.ml_model }} &amp;
          {{ dashboard.ml_insights.model_metadata.dl_model }}
        </p>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Subject</th>
                <th>Attendance %</th>
                <th>Internal %</th>
                <th>ML Risk Level</th>
                <th>DL Projected Score</th>
                <th>Est. SGPA</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in dashboard.ml_insights.subjects" :key="s.code">
                <td><strong>{{ s.code }}</strong> — {{ s.name }}</td>
                <td>{{ s.attendance_pct }}%</td>
                <td>{{ s.internal_pct }}%</td>
                <td>
                  <span :class="['badge', statusBadgeClass(s.risk_level)]">{{ s.risk_level }}</span>
                </td>
                <td><strong>{{ s.predicted_final_percentage }}%</strong></td>
                <td>{{ s.predicted_sgpa }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.dashboard-col {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.kpi-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.kpi-label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-muted);
}

.kpi-value {
  font-size: 28px;
  font-weight: 800;
  color: var(--text);
}

.kpi-value.kpi-sm {
  font-size: 22px;
}

.kpi-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: var(--text-muted);
  margin-top: auto;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.tabs {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.tab-btn {
  padding: 8px 14px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-muted);
  font-weight: 600;
  font-size: 13px;
  cursor: pointer;
}

.tab-btn.active {
  background: var(--primary);
  color: #fff;
  border-color: var(--primary);
}

.actions {
  display: flex;
  gap: 8px;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 14px;
}

.section-head h3,
.card h3 {
  margin: 0 0 4px;
  font-size: 17px;
}

.muted {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--text-muted);
}

.subject-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
}

.subject-card {
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px;
  background: var(--surface-alt);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.subj-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
}

.subj-code {
  font-size: 11px;
  font-weight: 700;
  color: var(--primary);
}

.subj-top h4 {
  margin: 2px 0;
  font-size: 15px;
}

.subj-fac {
  font-size: 12px;
  color: var(--text-muted);
}

.subj-stats {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: 13px;
}

.subj-stats strong {
  font-size: 20px;
}

.predictor-box {
  font-size: 12.5px;
  padding: 6px 8px;
  border-radius: 8px;
  background: #fff;
  border: 1px solid var(--border);
}

.need-text {
  color: var(--danger);
}

.safe-text {
  color: var(--safe);
}

.sim-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr 1fr 0.8fr;
  gap: 14px;
  align-items: center;
  margin-top: 10px;
}

@media (max-width: 760px) {
  .sim-grid {
    grid-template-columns: 1fr;
  }
}

.sim-grid label {
  display: block;
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 6px;
}

.sim-select,
.filter-select {
  width: 100%;
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid #cbd5e1;
  background: #fff;
}

.filter-select {
  width: auto;
}

.slider {
  width: 100%;
}

.sim-result {
  text-align: center;
  padding: 10px;
  background: var(--surface-alt);
  border-radius: 10px;
  border: 1px solid var(--border);
}

.sim-label {
  display: block;
  font-size: 11px;
  color: var(--text-muted);
}

.sim-pct {
  font-size: 24px;
  font-weight: 800;
}

.stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.assess-pill {
  display: inline-block;
  margin-right: 6px;
  padding: 2px 8px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 6px;
  font-size: 12px;
}

.notice-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.notice-item {
  padding: 12px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--surface-alt);
}

.notice-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.notice-item p {
  margin: 6px 0;
  font-size: 13.5px;
}

.notice-item small {
  color: var(--text-muted);
}

.error-state {
  color: var(--danger);
}
</style>
