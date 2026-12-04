import type { HeatmapResponse, PlanRequest, PlanResponse, Place, PlannedRoute } from './types'

const BASE = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let resp: Response
  try {
    resp = await fetch(`${BASE}${path}`, init)
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new ApiError('Cannot reach the server. Check your connection and try again.')
  }
  const data = await resp.json().catch(() => null)
  if (!resp.ok) {
    throw new ApiError(describeError(data) ?? `Request failed (${resp.status}).`)
  }
  return data as T
}

/** Flatten DRF validation errors ({field: [msgs]}) or {error: msg} into one sentence. */
export function describeError(data: unknown): string | null {
  if (!data || typeof data !== 'object') return null
  const obj = data as Record<string, unknown>
  if (typeof obj.error === 'string') return obj.error
  const parts = Object.entries(obj).map(([field, msgs]) => {
    const text = Array.isArray(msgs) ? msgs.join(' ') : typeof msgs === 'string' ? msgs : 'invalid'
    return field === 'non_field_errors' ? text : `${field}: ${text}`
  })
  return parts.length ? parts.join(' ') : null
}

const json = (body: unknown, signal?: AbortSignal): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
  signal,
})

export const searchPlaces = (q: string, signal?: AbortSignal) =>
  request<Place[]>(`/api/geocode?q=${encodeURIComponent(q)}`, { signal })

export const planTrip = (body: PlanRequest, signal?: AbortSignal) =>
  request<PlanResponse>('/api/plan', json(body, signal))

export const fetchHeatmap = (routes: PlannedRoute[], loadLbs: number, signal?: AbortSignal) =>
  request<HeatmapResponse>(
    '/api/heatmap',
    json({ routes: routes.map((r) => r.geometry.coordinates), load_lbs: loadLbs }, signal),
  )
