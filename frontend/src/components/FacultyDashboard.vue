<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { apiRequest } from '../api'

const emit = defineEmits(['latency'])

const loading = ref(true)
const dashboard = ref(null)
const selectedSubjectId = ref(null)
const selectedDate = ref('')
const hourSlot = ref(1)
const statuses = reactive({})
const saving = ref(false)
const toast = ref('')
const error = ref('')

// Announcement form
const annTitle = ref('')
const annContent = ref('')
const annCategory = ref('Attendance')
const postingAnn = ref(false)

async function loadFacultyDashboard() {
  loading.value = true
  error.value = ''
  try {
    const { data, latencyMs } = await apiRequest('/api/faculty/dashboard')
    dashboard.value = data
    emit('latency', latencyMs)
    if (!selectedDate.value) selectedDate.value = data.today
    if (data.subjects.length && !selectedSubjectId.value) {
      selectedSubjectId.value = data.subjects[0].id
    }
    syncDefaultStatuses()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

const activeSubject = computed(() => {
  if (!dashboard.value) return null
  return (
    dashboard.value.subjects.find((s) => s.id === selectedSubjectId.value) ||
    dashboard.value.subjects[0]
  )
})

function syncDefaultStatuses() {
  if (!activeSubject.value) return
  for (const st of activeSubject.value.students) {
    if (!statuses[st.id]) {
      statuses[st.id] = 'present'
    }
  }
}

watch(activeSubject, syncDefaultStatuses)

function markAll(val) {
  if (!activeSubject.value) return
  for (const st of activeSubject.value.students) {
    statuses[st.id] = val
  }
}

async function saveAttendance() {
  if (!activeSubject.value) return
  saving.value = true
  toast.value = ''
  error.value = ''
  try {
    const entries = activeSubject.value.students.map((st) => ({
      student_id: st.id,
      status: statuses[st.id] || 'present',
    }))
    const { data, latencyMs } = await apiRequest('/api/faculty/attendance/mark', {
      method: 'POST',
      body: JSON.stringify({
        subject_id: activeSubject.value.id,
        date: selectedDate.value,
        hour_slot: Number(hourSlot.value),
        entries,
      }),
    })
    emit('latency', latencyMs)
    toast.value = data.message
    await loadFacultyDashboard()
  } catch (err) {
    error.value = err.message
  } finally {
    saving.value = false
  }
}

async function publishAnnouncement() {
  if (!annTitle.value.trim() || !annContent.value.trim()) return
  postingAnn.value = true
  try {
    const { data, latencyMs } = await apiRequest('/api/announcements', {
      method: 'POST',
      body: JSON.stringify({
        title: annTitle.value,
        content: annContent.value,
        category: annCategory.value,
      }),
    })
    emit('latency', latencyMs)
    annTitle.value = ''
    annContent.value = ''
    toast.value = data.message
    await loadFacultyDashboard()
  } catch (err) {
    error.value = err.message
  } finally {
    postingAnn.value = false
  }
}

onMounted(loadFacultyDashboard)
</script>

<template>
  <div class="faculty-col">
    <div v-if="loading && !dashboard" class="card">Loading faculty workspace...</div>

    <template v-else-if="dashboard">
      <div class="card">
        <div class="header-row">
          <div>
            <h3>Fast Batch Attendance Marking (Core Feature)</h3>
            <p class="muted">
              Single-screen marking designed to replace slow multi-step Linways attendance entry.
            </p>
          </div>
          <div class="bulk-btns">
            <button type="button" class="btn btn-secondary" @click="markAll('present')">
              Mark All Present
            </button>
            <button type="button" class="btn btn-secondary" @click="markAll('absent')">
              Mark All Absent
            </button>
          </div>
        </div>

        <div class="controls-grid">
          <div>
            <label>Subject</label>
            <select v-model="selectedSubjectId">
              <option v-for="s in dashboard.subjects" :key="s.id" :value="s.id">
                {{ s.code }} — {{ s.name }}
              </option>
            </select>
          </div>
          <div>
            <label>Date</label>
            <input v-model="selectedDate" type="date" />
          </div>
          <div>
            <label>Hour Slot</label>
            <select v-model="hourSlot">
              <option v-for="h in [1, 2, 3, 4, 5, 6]" :key="h" :value="h">Hour {{ h }}</option>
            </select>
          </div>
        </div>

        <div v-if="toast" class="toast-ok">{{ toast }}</div>
        <div v-if="error" class="toast-err">{{ error }}</div>

        <div v-if="activeSubject" class="table-wrap" style="margin-top: 14px">
          <table>
            <thead>
              <tr>
                <th>Adm No.</th>
                <th>Register No.</th>
                <th>Student Name</th>
                <th>Current %</th>
                <th>75% Status</th>
                <th>Mark Today</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="st in activeSubject.students" :key="st.id">
                <td><strong>{{ st.admission_no }}</strong></td>
                <td>{{ st.register_no }}</td>
                <td>{{ st.full_name }}</td>
                <td>{{ st.percentage }}% ({{ st.attended }}/{{ st.total }})</td>
                <td>
                  <span
                    :class="[
                      'badge',
                      st.status === 'Safe'
                        ? 'badge-safe'
                        : st.status === 'Borderline'
                          ? 'badge-warn'
                          : 'badge-danger',
                    ]"
                  >
                    {{ st.status }}
                  </span>
                </td>
                <td>
                  <div class="toggle-group">
                    <button
                      type="button"
                      :class="['toggle-pill', { present: statuses[st.id] === 'present' }]"
                      @click="statuses[st.id] = 'present'"
                    >
                      Present
                    </button>
                    <button
                      type="button"
                      :class="['toggle-pill', { absent: statuses[st.id] === 'absent' }]"
                      @click="statuses[st.id] = 'absent'"
                    >
                      Absent
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="save-bar">
          <button type="button" class="btn btn-primary" :disabled="saving" @click="saveAttendance">
            {{ saving ? 'Saving Attendance...' : 'Submit Attendance to Database' }}
          </button>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.faculty-col {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}

.card h3 {
  margin: 0 0 4px;
}

.muted {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--text-muted);
}

.bulk-btns {
  display: flex;
  gap: 8px;
}

.controls-grid {
  display: grid;
  grid-template-columns: 1.5fr 1fr 0.8fr;
  gap: 12px;
  margin-top: 8px;
}

@media (max-width: 720px) {
  .controls-grid {
    grid-template-columns: 1fr;
  }
}

.controls-grid label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  margin-bottom: 5px;
}

.controls-grid select,
.controls-grid input,
.ann-form input,
.ann-form select,
.ann-form textarea {
  width: 100%;
  padding: 9px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 9px;
  background: #fff;
}

.toggle-group {
  display: inline-flex;
  gap: 6px;
}

.toggle-pill {
  padding: 5px 11px;
  border-radius: 8px;
  border: 1px solid #cbd5e1;
  background: #fff;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.toggle-pill.present {
  background: var(--safe-bg);
  color: var(--safe);
  border-color: #86efac;
}

.toggle-pill.absent {
  background: var(--danger-bg);
  color: var(--danger);
  border-color: #fca5a5;
}

.save-bar {
  margin-top: 14px;
  display: flex;
  justify-content: flex-end;
}

.toast-ok {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--safe-bg);
  color: var(--safe);
  font-weight: 600;
  font-size: 13px;
}

.toast-err {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--danger-bg);
  color: var(--danger);
  font-weight: 600;
  font-size: 13px;
}

.ann-form {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.ann-row {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 10px;
}
</style>
