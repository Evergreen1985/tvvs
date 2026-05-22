const BASE = '/api'

function authHeaders(extra = {}) {
  const token = localStorage.getItem('tvvs_token')
  return token ? { Authorization: `Bearer ${token}`, ...extra } : extra
}

async function del(path) {
  const res = await fetch(BASE + path, { method: 'DELETE', headers: authHeaders() })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  if (res.status !== 204) return res.json()
}

async function get(path) {
  const res = await fetch(BASE + path, { headers: authHeaders() })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json()
}

async function patch(path, body) {
  const res = await fetch(BASE + path, {
    method: 'PATCH',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json()
}

async function post(path, body) {
  const res = await fetch(BASE + path, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json()
}

async function upload(path, formData) {
  const res = await fetch(BASE + path, {
    method: 'POST',
    headers: authHeaders(),
    body: formData,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `${res.status} ${res.statusText}`)
  }
  return res.json()
}

export const api = {
  // Analytics
  summary: () => get('/analytics/summary'),
  trend: (days = 7) => get(`/analytics/trend?days=${days}`),
  confidenceDist: () => get('/analytics/confidence-distribution'),

  // Validation cases
  submitFile: (file, countryCode) => {
    const fd = new FormData()
    fd.append('file', file)
    if (countryCode) fd.append('country_code', countryCode)
    return upload('/validation/submit/file', fd)
  },
  cases: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return get(`/validation/cases${q ? '?' + q : ''}`)
  },
  getCase: (id) => get(`/validation/case/${id}`),
  updateCaseNotes: (id, notes) =>
    patch(`/validation/case/${id}/notes?notes=${encodeURIComponent(notes)}`),

  // Review queue
  queue: (resolved = false) => get(`/review/queue?resolved=${resolved}`),
  queueStats: () => get('/review/queue/stats'),
  decide: (reviewId, body) => post(`/review/decide/${reviewId}`, body),
  auditTrail: (caseId) => get(`/review/audit/${caseId}`),

  // Leads
  leads: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return get(`/leads/${q ? '?' + q : ''}`)
  },
  leadStats: () => get('/leads/stats'),
  updateLeadStatus: (id, status, notes) =>
    patch(`/leads/${id}/status?status=${encodeURIComponent(status)}${notes ? `&notes=${encodeURIComponent(notes)}` : ''}`),
  updateLeadNotes: (id, notes) =>
    patch(`/leads/${id}/notes?notes=${encodeURIComponent(notes)}`),

  // Email
  sendEmail: (payload) => post('/email/send', payload),
  emailConfig: () => get('/email/config'),

  // Traffic Studies
  getStudies: (studyType) => {
    const q = studyType ? `?study_type=${studyType}` : ''
    return get(`/studies/${q}`)
  },
  getStudy: (id) => get(`/studies/${id}`),
  studySummary: (id, type) => get(`/studies/${id}/${type}/summary`),
  studyRecords: (id, type, params = {}) => {
    const q = new URLSearchParams(params).toString()
    return get(`/studies/${id}/${type}${q ? '?' + q : ''}`)
  },

  // Bulk upload
  bulkUpload: (file, countryCode) => {
    const fd = new FormData()
    fd.append('file', file)
    if (countryCode) fd.append('country_code', countryCode)
    return upload('/validation/submit/bulk', fd)
  },

  // Feedback & retraining
  labelCase: (id, data) => post(`/feedback/label/${id}`, data),
  getLabel: (id) => get(`/feedback/label/${id}`).catch(() => null),
  feedbackStats: () => get('/feedback/stats'),
  feedbackList: (limit = 50) => get(`/feedback/list?limit=${limit}`),
  exportFeedback: () => {
    const token = localStorage.getItem('tvvs_token')
    const headers = token ? { Authorization: `Bearer ${token}` } : {}
    return fetch(`${BASE}/feedback/export`, { headers })
      .then(res => { if (!res.ok) throw new Error(res.statusText); return res.blob() })
      .then(blob => {
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url; a.download = 'tvvs-training-data.jsonl'; a.click()
        URL.revokeObjectURL(url)
      })
  },

  // Reports (PDF download)
  downloadCasePdf: (id) => {
    const token = localStorage.getItem('tvvs_token')
    const headers = token ? { Authorization: `Bearer ${token}` } : {}
    return fetch(`${BASE}/reports/validation/${id}`, { headers })
      .then(res => { if (!res.ok) throw new Error(res.statusText); return res.blob() })
      .then(blob => {
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url; a.download = `TVVS-case-${id.slice(0,8)}.pdf`; a.click()
        URL.revokeObjectURL(url)
      })
  },
  downloadStudyPdf: (id, ref) => {
    const token = localStorage.getItem('tvvs_token')
    const headers = token ? { Authorization: `Bearer ${token}` } : {}
    return fetch(`${BASE}/reports/study/${id}`, { headers })
      .then(res => { if (!res.ok) throw new Error(res.statusText); return res.blob() })
      .then(blob => {
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url; a.download = `TVVS-${ref || id.slice(0,8)}.pdf`; a.click()
        URL.revokeObjectURL(url)
      })
  },

  // Users (admin)
  users: () => get('/auth/users'),
  createUser: (data) => post('/auth/users', data),
  updateUser: (id, data) => patch(`/auth/users/${id}`, data),
  toggleUser: (id) => patch(`/auth/users/${id}/toggle`),

  // Extended analytics
  monthlyCases: (months = 12) => get(`/analytics/monthly-cases?months=${months}`),
  slaPerformance: () => get('/analytics/sla-performance'),
  studyStats: () => get('/analytics/study-stats'),

  // Evidence Documents
  caseDocuments: (caseId) => get(`/documents/case/${caseId}`),
  uploadDocument: (caseId, file, docType = 'evidence', description = '') => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('doc_type', docType)
    fd.append('description', description)
    return upload(`/documents/upload/${caseId}`, fd)
  },
  deleteDocument: (docId) => del(`/documents/${docId}`),
  documentFileUrl: (docId) => `/api/documents/file/${docId}`,
  primaryFileUrl: (caseId) => `/api/documents/primary/${caseId}`,

  // Model Configuration
  modelConfigs: () => get('/model-config'),
  updateModelConfig: (stage, data) => {
    const { provider, model_variant, api_key, api_secret, api_endpoint } = data
    return fetch('/api/model-config/' + stage, {
      method: 'PUT',
      headers: authHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ provider, model_variant: model_variant || null,
        api_key: api_key || null, api_secret: api_secret || null,
        api_endpoint: api_endpoint || null }),
    }).then(r => { if (!r.ok) return r.json().then(e => { throw new Error(e.detail || r.statusText) }); return r.json() })
  },
  testModelConfig: (stage) => fetch('/api/model-config/' + stage + '/test', {
    method: 'POST', headers: authHeaders(),
  }).then(r => r.json()),

  // Journey Analysis
  journeyRoutes: () => get('/journey/routes'),
  createRoute: (data) => post('/journey/routes', data),
  deleteRoute: (id) => del(`/journey/routes/${id}`),
  suspiciousJourneys: (studyId) => get(`/journey/suspicious${studyId ? '?study_id=' + studyId : ''}`),
  captureImageUrl: (captureId) => `/api/journey/capture-image/${captureId}`,

  // Registry
  registryLookup: (plate, countryCode) => {
    const q = new URLSearchParams({ plate, ...(countryCode ? { country_code: countryCode } : {}) })
    return get(`/registry/lookup?${q}`)
  },
  registrySources: () => get('/registry/sources'),

  // Demo pipeline (admin)
  demoRequests: (status) => {
    const q = status ? `?status=${status}` : ''
    return get(`/demo/requests${q}`)
  },
  demoSchedule: (id) => post(`/demo/requests/${id}/schedule`, {}),
  demoGeneratePPT: (id) => post(`/demo/requests/${id}/ppt`, {}),
  demoUpdateStatus: (id, status) => patch(`/demo/requests/${id}`, { status }),
  demoAnalyzeTranscript: (id, transcript) => post(`/demo/requests/${id}/analyze`, { transcript }),
  demoGoogleStatus: () => get('/demo/google/status'),
  demoGoogleAuthCode: (code) => post('/demo/google/auth-code', { code }),
}
