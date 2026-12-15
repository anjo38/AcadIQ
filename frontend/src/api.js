const TOKEN_KEY = 'scga_ams_token'
const USER_KEY = 'scga_ams_user'

export function getSavedAuth() {
  const token = localStorage.getItem(TOKEN_KEY)
  const rawUser = localStorage.getItem(USER_KEY)
  try {
    return {
      token,
      user: rawUser ? JSON.parse(rawUser) : null,
    }
  } catch {
    return { token: null, user: null }
  }
}

export function saveAuth(token, user) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export async function apiRequest(path, options = {}) {
  const { token } = getSavedAuth()
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const start = performance.now()
  const response = await fetch(path, {
    ...options,
    headers,
  })
  const clientElapsedMs = Math.round(performance.now() - start)
  const serverMs = response.headers.get('X-Process-Time-Ms')

  if (!response.ok) {
    let detail = `Request failed (${response.status})`
    try {
      const errBody = await response.json()
      if (errBody?.detail) detail = errBody.detail
    } catch {
      // ignore
    }
    const err = new Error(detail)
    err.status = response.status
    throw err
  }

  if (options.rawResponse) {
    return { response, clientElapsedMs, serverMs }
  }

  const data = await response.json()
  return {
    data,
    latencyMs: serverMs ? Number(serverMs) : clientElapsedMs,
  }
}

export async function downloadPdfReport() {
  const { token } = getSavedAuth()
  const response = await fetch('/api/student/report/pdf', {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) {
    throw new Error('Could not generate PDF report')
  }
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'SGC_Attendance_AI_Report.pdf'
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
