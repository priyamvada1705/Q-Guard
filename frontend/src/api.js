// All calls to the Q-Guard FastAPI backend go through this file.
// Errors are thrown as ApiError with the backend's code and a readable message.

export class ApiError extends Error {
  constructor(status, code, message, details = {}) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

const UNREACHABLE =
  'Cannot reach the Q-Guard backend. Start it with: uvicorn app.main:app (port 8000).'

async function request(method, path, body) {
  let response
  try {
    response = await fetch(path, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'BACKEND_UNREACHABLE', UNREACHABLE)
  }

  const data = await response.json().catch(() => null)
  if (response.ok) return data

  const error = data?.error
  if (!error && response.status >= 500) {
    // The Vite proxy answers 5xx without a JSON body when the backend is down.
    throw new ApiError(response.status, 'BACKEND_UNREACHABLE', UNREACHABLE)
  }
  throw new ApiError(
    response.status,
    error?.code ?? 'HTTP_ERROR',
    error?.message ?? `Request failed with status ${response.status}.`,
    error?.details,
  )
}

export const api = {
  health: () => request('GET', '/api/health'),
  wallet: () => request('GET', '/api/wallet'),
  generateKeys: () => request('POST', '/api/keys/generate', {}),
  prepare: (to, amount) => request('POST', '/api/transactions/prepare', { to, amount }),
  verify: (tx, signature) => request('POST', '/api/transactions/verify', { tx, signature }),
  submit: (tx, signature) => request('POST', '/api/transactions/submit', { tx, signature }),
  history: (limit = 50, offset = 0) =>
    request('GET', `/api/transactions?limit=${limit}&offset=${offset}`),
  quantum: (experiment, numQubits, shots) =>
    request('POST', '/api/quantum/random', { experiment, numQubits, shots }),
}

export function shorten(value, start = 10, end = 6) {
  if (!value || value.length <= start + end + 3) return value
  return `${value.slice(0, start)}…${value.slice(-end)}`
}

export function formatTime(unixSeconds) {
  return new Date(unixSeconds * 1000).toLocaleString()
}
