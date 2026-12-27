import axios from 'axios'
const base = (import.meta as any).env.VITE_API_URL || (location.hostname.endsWith('.vercel.app') ? 'https://twiggy-genie-api-0ct5.onrender.com' : '')
export const api = axios.create({ baseURL: base + '/api' })
api.interceptors.request.use(c => { c.headers.Authorization = `Bearer ${sessionStorage.token ?? ''}`; return c })
export const errorText = (e: any): string => e.response?.data?.error ?? (typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Request failed. Check your details and try again.')

// SSE over fetch, so the bearer token stays in a header
export async function sse(path: string, on: (event: string, data: any) => void, body?: object, signal?: AbortSignal) {
  const r = await fetch(base + '/api' + path, { method: body ? 'POST' : 'GET', signal, body: body && JSON.stringify(body),
    headers: { Authorization: `Bearer ${sessionStorage.token}`, 'Content-Type': 'application/json' } })
  if (!r.ok) throw { response: { data: await r.json().catch(() => ({})) } }
  const reader = r.body!.pipeThrough(new TextDecoderStream()).getReader()
  let buf = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) return
    const parts = (buf += value).split('\n\n'); buf = parts.pop()!
    for (const p of parts) { const [e, d] = p.split('\n'); on(e.slice(7), JSON.parse(d.slice(6))) }
  }
}

