<script setup>
import { onMounted, ref } from 'vue'
import { apiRequest } from '../api'

const emit = defineEmits(['latency'])

const loading = ref(true)
const overview = ref(null)
const vecQuery = ref('condonation rule for 70% attendance')
const vecResults = ref([])
const searchingVec = ref(false)

async function loadOverview() {
  loading.value = true
  try {
    const { data, latencyMs } = await apiRequest('/api/admin/overview')
    overview.value = data
    emit('latency', latencyMs)
  } finally {
    loading.value = false
  }
}

async function runVectorSearch() {
  if (!vecQuery.value.trim()) return
  searchingVec.value = true
  try {
    const { data, latencyMs } = await apiRequest(
      `/api/ai/vector-search?q=${encodeURIComponent(vecQuery.value)}&top_k=3`
    )
    emit('latency', latencyMs)
    vecResults.value = data.results
  } finally {
    searchingVec.value = false
  }
}

onMounted(() => {
  loadOverview()
  runVectorSearch()
})
</script>

<template>
  <div class="admin-col">
    <div v-if="loading && !overview" class="card">Loading admin analytics...</div>

    <template v-else-if="overview">
      <div class="grid-kpi">
        <div class="card">
          <div class="k-label">Students Enrolled</div>
          <div class="k-val">{{ overview.counts.students }}</div>
        </div>
        <div class="card">
          <div class="k-label">Subjects Active</div>
          <div class="k-val">{{ overview.counts.subjects }}</div>
        </div>
        <div class="card">
          <div class="k-label">Attendance Logs</div>
          <div class="k-val">{{ overview.counts.attendance_records }}</div>
        </div>
        <div class="card">
          <div class="k-label">Vector DB Docs</div>
          <div class="k-val">{{ overview.ai_stack.vector_db.document_count }}</div>
        </div>
      </div>

      <div class="card">
        <h3>Active AI &amp; Database Technology Stack</h3>
        <div class="stack-grid">
          <div class="stack-box">
            <strong>Relational Database</strong>
            <p>{{ overview.ai_stack.database }}</p>
          </div>
          <div class="stack-box">
            <strong>ML + Deep Learning</strong>
            <p>{{ overview.ai_stack.ml_and_dl.ml_model }}</p>
            <p>{{ overview.ai_stack.ml_and_dl.dl_model }}</p>
          </div>
          <div class="stack-box">
            <strong>Vector Database</strong>
            <p>{{ overview.ai_stack.vector_db.engine }}</p>
            <p>
              Dims: {{ overview.ai_stack.vector_db.embedding_dimensions }} | Vocab:
              {{ overview.ai_stack.vector_db.vocabulary_size }}
            </p>
          </div>
        </div>
      </div>

      <div class="card">
        <h3>Student Attendance &amp; ML Risk Overview</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Register No.</th>
                <th>Student</th>
                <th>Overall Attendance</th>
                <th>At-Risk Subjects</th>
                <th>ML Risk</th>
                <th>DL Est. SGPA</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="st in overview.students" :key="st.id">
                <td><strong>{{ st.register_no }}</strong></td>
                <td>{{ st.full_name }}</td>
                <td>{{ st.overall_pct }}%</td>
                <td>{{ st.at_risk_subjects }}</td>
                <td>
                  <span
                    :class="[
                      'badge',
                      st.ml_risk === 'Low Risk'
                        ? 'badge-safe'
                        : st.ml_risk === 'Moderate Risk'
                          ? 'badge-warn'
                          : 'badge-danger',
                    ]"
                  >
                    {{ st.ml_risk }}
                  </span>
                </td>
                <td><strong>{{ st.predicted_sgpa }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3>Vector Database Semantic Search Inspector</h3>
        <form class="vec-bar" @submit.prevent="runVectorSearch">
          <input v-model="vecQuery" type="text" placeholder="Search college policies & notices..." />
          <button type="submit" class="btn btn-primary" :disabled="searchingVec">
            Search Vectors
          </button>
        </form>
        <div class="vec-results">
          <div v-for="r in vecResults" :key="r.id" class="vec-item">
            <div class="vec-top">
              <strong>{{ r.title }}</strong>
              <span class="badge badge-info">Cosine Sim: {{ r.similarity_score }}</span>
            </div>
            <p>{{ r.content }}</p>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.admin-col {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.k-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
}

.k-val {
  font-size: 28px;
  font-weight: 800;
  margin-top: 4px;
}

.card h3 {
  margin: 0 0 12px;
}

.stack-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.stack-box {
  padding: 12px;
  border-radius: 10px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
}

.stack-box p {
  margin: 4px 0 0;
  font-size: 12.5px;
  color: var(--text-muted);
}

.vec-bar {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.vec-bar input {
  flex: 1;
  padding: 9px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 9px;
}

.vec-results {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.vec-item {
  padding: 10px 12px;
  border-radius: 9px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
}

.vec-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.vec-item p {
  margin: 5px 0 0;
  font-size: 13px;
}
</style>
