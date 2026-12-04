import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, fetchHeatmap, planTrip } from './api'
import { HeatmapControl } from './components/HeatmapControl'
import { MapView } from './components/MapView'
import { PlanForm } from './components/PlanForm'
import { RouteCard } from './components/RouteCard'
import type { HeatmapResponse, PlanRequest, PlanResponse } from './types'

const message = (err: unknown) => (err instanceof ApiError ? err.message : 'Something went wrong. Please try again.')

export default function App() {
  const [plan, setPlan] = useState<PlanResponse | null>(null)
  const [selected, setSelected] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [heatmap, setHeatmap] = useState<HeatmapResponse | null>(null)
  const [heatLoading, setHeatLoading] = useState(false)
  const [heatError, setHeatError] = useState<string | null>(null)
  const [hour, setHour] = useState(0)
  const [showHeat, setShowHeat] = useState(true)
  const abort = useRef<AbortController | null>(null)

  // The slider can fire far faster than the display refreshes: coalesce to one update per frame.
  const pendingHour = useRef(0)
  const frame = useRef<number | null>(null)
  const onHour = useCallback((h: number) => {
    pendingHour.current = h
    if (frame.current === null) {
      frame.current = requestAnimationFrame(() => {
        frame.current = null
        setHour(pendingHour.current)
      })
    }
  }, [])
  useEffect(() => () => void (frame.current !== null && cancelAnimationFrame(frame.current)), [])

  async function submit(request: PlanRequest) {
    abort.current?.abort()
    const ctrl = new AbortController()
    abort.current = ctrl
    setLoading(true)
    setError(null)
    setHeatmap(null)
    setHeatError(null)
    try {
      const result = await planTrip(request, ctrl.signal)
      setPlan(result)
      setSelected(result.recommended_index)
      setLoading(false)
      setHeatLoading(true)
      // One request for the whole 0-48 h forecast; afterwards the slider is purely client-side.
      fetchHeatmap(result.routes, request.load_lbs, ctrl.signal)
        .then(setHeatmap)
        .catch((err) => {
          if (!(err instanceof DOMException && err.name === 'AbortError')) setHeatError(message(err))
        })
        .finally(() => setHeatLoading(false))
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return
      setError(message(err))
      setLoading(false)
    }
  }

  return (
    <div className="layout">
      <aside className="panel">
        <h1>Weather-aware truck routing</h1>
        <p className="sub">Compare three routes by weather risk for your load and departure time.</p>
        <PlanForm loading={loading} onSubmit={submit} />
        {loading && <p className="status">Finding routes and checking the forecast along each one...</p>}
        {error && <p className="error banner" role="alert">{error}</p>}
        {plan?.notice && <p className="notice">{plan.notice}</p>}
        {plan && (
          <section className="routes" aria-label="Routes">
            {plan.routes.map((route, i) => (
              <RouteCard
                key={i}
                index={i}
                route={route}
                recommended={i === plan.recommended_index}
                selected={i === selected}
                explanation={plan.explanation}
                onSelect={() => setSelected(i)}
              />
            ))}
            <p className="fine">
              Travel times use OSRM car durations times {plan.truck_time_factor} for trucks. Click a checkpoint on the map for details.
            </p>
          </section>
        )}
      </aside>
      <main className="map-wrap">
        <MapView plan={plan} selected={selected} heatmap={heatmap} hour={hour} showHeatmap={showHeat} />
        <HeatmapControl
          start={heatmap?.start ?? null}
          hour={hour}
          loading={heatLoading}
          error={heatError}
          visible={showHeat}
          onHour={onHour}
          onVisible={setShowHeat}
        />
      </main>
    </div>
  )
}
