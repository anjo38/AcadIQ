<script setup>
import { nextTick, ref } from 'vue'
import { apiRequest, downloadPdfReport } from '../api'

const emit = defineEmits(['latency'])

const input = ref('')
const sending = ref(false)
const speakReplies = ref(false)
const listening = ref(false)
const chatScroll = ref(null)

const messages = ref([
  {
    role: 'assistant',
    reply:
      'Hello! I am your AI Academic Agent. Ask me about your attendance, classes needed for 75%, ML risk prediction, internal marks, or college condonation rules.',
    tools_used: [],
    table: null,
    sources: [],
    pdf_export_available: false,
  },
])

const quickPrompts = [
  'Show my low attendance subjects and 75% predictor',
  'Predict my semester attendance risk using ML',
  'What is the college 75% attendance condonation rule?',
  'Show my full attendance summary as a table',
]

async function scrollToBottom() {
  await nextTick()
  if (chatScroll.value) {
    chatScroll.value.scrollTop = chatScroll.value.scrollHeight
  }
}

async function sendMessage(customText = null) {
  const text = (customText ?? input.value).trim()
  if (!text || sending.value) return

  if (!customText) input.value = ''
  messages.value.push({ role: 'user', reply: text })
  await scrollToBottom()

  sending.value = true
  try {
    const { data, latencyMs } = await apiRequest('/api/ai/chat', {
      method: 'POST',
      body: JSON.stringify({ message: text }),
    })
    emit('latency', latencyMs)
    messages.value.push({
      role: 'assistant',
      ...data,
    })
    if (speakReplies.value && 'speechSynthesis' in window) {
      const utter = new SpeechSynthesisUtterance(data.reply.replace(/\*\*/g, ''))
      window.speechSynthesis.cancel()
      window.speechSynthesis.speak(utter)
    }
  } catch (err) {
    messages.value.push({
      role: 'assistant',
      reply: `Error: ${err.message}`,
      tools_used: [],
    })
  } finally {
    sending.value = false
    await scrollToBottom()
  }
}

function startVoiceInput() {
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRecognition) {
    alert('Voice input requires Chrome/Edge Web Speech API support.')
    return
  }
  const recognition = new SpeechRecognition()
  recognition.lang = 'en-IN'
  listening.value = true
  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript
    input.value = transcript
    listening.value = false
    sendMessage(transcript)
  }
  recognition.onerror = () => {
    listening.value = false
  }
  recognition.onend = () => {
    listening.value = false
  }
  recognition.start()
}

async function handlePdfDownload() {
  try {
    await downloadPdfReport()
  } catch (err) {
    alert(err.message)
  }
}

function formatBold(text) {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br/>')
}
</script>

<template>
  <aside class="card agent-panel">
    <div class="agent-header">
      <div>
        <h3>AI Academic Agent</h3>
        <p class="agent-sub">Function Calling + ML/DL + Vector RAG</p>
      </div>
      <label class="voice-toggle">
        <input v-model="speakReplies" type="checkbox" />
        <span>Voice Reply</span>
      </label>
    </div>

    <div class="prompt-chips">
      <button
        v-for="p in quickPrompts"
        :key="p"
        type="button"
        class="chip-btn"
        :disabled="sending"
        @click="sendMessage(p)"
      >
        {{ p }}
      </button>
    </div>

    <div ref="chatScroll" class="chat-body">
      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        :class="['bubble', msg.role === 'user' ? 'bubble-user' : 'bubble-ai']"
      >
        <div class="bubble-text" v-html="formatBold(msg.reply)"></div>

        <div v-if="msg.tools_used && msg.tools_used.length" class="tools-row">
          <span v-for="t in msg.tools_used" :key="t" class="tool-pill">⚙ {{ t }}</span>
        </div>

        <div v-if="msg.table" class="table-wrap chat-table">
          <table>
            <thead>
              <tr>
                <th v-for="col in msg.table.columns" :key="col">{{ col }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(row, rIdx) in msg.table.rows" :key="rIdx">
                <td v-for="(cell, cIdx) in row" :key="cIdx">{{ cell }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="msg.sources && msg.sources.length" class="rag-sources">
          <div class="rag-label">Vector DB Sources:</div>
          <div v-for="src in msg.sources" :key="src.id" class="rag-item">
            <strong>{{ src.title }}</strong> (sim: {{ src.similarity_score }})
          </div>
        </div>

        <div v-if="msg.pdf_export_available" class="chat-actions">
          <button type="button" class="btn btn-secondary btn-sm" @click="handlePdfDownload">
            Download Attendance PDF Report
          </button>
        </div>
      </div>

      <div v-if="sending" class="bubble bubble-ai">
        <span class="typing">Running SQL + ML + Vector tools...</span>
      </div>
    </div>

    <form class="chat-input-row" @submit.prevent="sendMessage()">
      <input
        v-model="input"
        type="text"
        placeholder="Ask anything (e.g. How many classes for 75%?)"
        :disabled="sending"
      />
      <button
        type="button"
        class="btn btn-secondary mic-btn"
        :title="listening ? 'Listening...' : 'Voice Input'"
        @click="startVoiceInput"
      >
        {{ listening ? '🎙...' : '🎙' }}
      </button>
      <button type="submit" class="btn btn-primary" :disabled="sending || !input.trim()">
        Send
      </button>
    </form>
  </aside>
</template>

<style scoped>
.agent-panel {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 106px);
  min-height: 540px;
  position: sticky;
  top: 84px;
  padding: 16px;
}

@media (max-width: 1080px) {
  .agent-panel {
    position: static;
    height: 580px;
  }
}

.agent-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 10px;
}

.agent-header h3 {
  margin: 0;
  font-size: 16px;
}

.agent-sub {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--text-muted);
}

.voice-toggle {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-muted);
  cursor: pointer;
}

.prompt-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 12px;
}

.chip-btn {
  background: var(--primary-soft);
  color: var(--primary);
  border: 1px solid #bfdbfe;
  border-radius: 999px;
  padding: 4px 10px;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  text-align: left;
}

.chip-btn:hover:not(:disabled) {
  background: #dbeafe;
}

.chat-body {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 8px 4px;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

.bubble {
  padding: 10px 12px;
  border-radius: 12px;
  font-size: 13.5px;
  max-width: 96%;
}

.bubble-user {
  align-self: flex-end;
  background: var(--primary);
  color: #fff;
}

.bubble-ai {
  align-self: flex-start;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  width: 100%;
}

.tools-row {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 8px;
}

.tool-pill {
  background: #e2e8f0;
  color: #334155;
  font-size: 10.5px;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 6px;
}

.chat-table {
  margin-top: 10px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 8px;
}

.chat-table th,
.chat-table td {
  padding: 6px 8px;
  font-size: 12px;
}

.rag-sources {
  margin-top: 8px;
  padding: 8px;
  background: #eef2ff;
  border-radius: 8px;
  font-size: 11.5px;
}

.rag-label {
  font-weight: 700;
  color: #3730a3;
  margin-bottom: 3px;
}

.chat-actions {
  margin-top: 10px;
}

.btn-sm {
  padding: 6px 10px;
  font-size: 12px;
}

.chat-input-row {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.chat-input-row input {
  flex: 1;
  padding: 9px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  font-size: 13.5px;
  outline: none;
}

.chat-input-row input:focus {
  border-color: var(--primary-light);
}

.mic-btn {
  padding: 8px 10px;
}

.typing {
  color: var(--text-muted);
  font-style: italic;
}
</style>
