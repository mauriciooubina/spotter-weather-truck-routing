import { useState } from 'react'
import { toLocalInputValue } from '../lib/format'
import { validateForm, type FormErrors } from '../lib/validate'
import type { Place, PlanRequest } from '../types'
import { PlaceInput } from './PlaceInput'

interface Props {
  loading: boolean
  onSubmit: (request: PlanRequest) => void
}

const EXAMPLE = {
  origin: { label: 'Chicago, Illinois', lat: 41.8756, lon: -87.6244 },
  destination: { label: 'Denver, Colorado', lat: 39.7392, lon: -104.9903 },
  load: '35000',
}

function defaultDeparture(): string {
  const d = new Date(Date.now() + 3_600_000)
  d.setMinutes(0, 0, 0)
  return toLocalInputValue(d)
}

export function PlanForm({ loading, onSubmit }: Props) {
  const [origin, setOrigin] = useState<Place | null>(null)
  const [destination, setDestination] = useState<Place | null>(null)
  const [load, setLoad] = useState('')
  const [departure, setDeparture] = useState(defaultDeparture)
  const [every, setEvery] = useState<10 | 25 | 50>(25)
  const [errors, setErrors] = useState<FormErrors>({})

  function submit(o: Place | null, d: Place | null, loadText: string) {
    const found = validateForm({ originSelected: !!o, destinationSelected: !!d, load: loadText, departure })
    setErrors(found)
    if (Object.keys(found).length || !o || !d) return
    onSubmit({
      origin: o,
      destination: d,
      departure: new Date(departure).toISOString(),
      load_lbs: Number(loadText),
      checkpoint_miles: every,
    })
  }

  function loadExample() {
    setOrigin(EXAMPLE.origin)
    setDestination(EXAMPLE.destination)
    setLoad(EXAMPLE.load)
    submit(EXAMPLE.origin, EXAMPLE.destination, EXAMPLE.load)
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        submit(origin, destination, load)
      }}
      noValidate
    >
      <PlaceInput label="Origin" value={origin} onChange={setOrigin} error={errors.origin} />
      <PlaceInput label="Destination" value={destination} onChange={setDestination} error={errors.destination} />
      <div className="row">
        <div className="field">
          <label htmlFor="departure">Departure (your local time)</label>
          <input id="departure" type="datetime-local" value={departure} onChange={(e) => setDeparture(e.target.value)} />
          {errors.departure && <p className="error">{errors.departure}</p>}
        </div>
        <div className="field">
          <label htmlFor="load">Cargo weight (lb)</label>
          <input id="load" inputMode="numeric" value={load} placeholder="35000" onChange={(e) => setLoad(e.target.value)} />
          {errors.load && <p className="error">{errors.load}</p>}
        </div>
      </div>
      <fieldset className="field">
        <legend>Checkpoint every</legend>
        <div className="segmented">
          {([10, 25, 50] as const).map((mi) => (
            <label key={mi} className={every === mi ? 'on' : ''}>
              <input type="radio" name="every" checked={every === mi} onChange={() => setEvery(mi)} />
              {mi} mi
            </label>
          ))}
        </div>
      </fieldset>
      <div className="actions">
        <button type="submit" className="primary" disabled={loading}>
          {loading ? 'Planning...' : 'Plan routes'}
        </button>
        <button type="button" className="ghost" disabled={loading} onClick={loadExample}>
          Try example: Chicago to Denver, 35,000 lb
        </button>
      </div>
    </form>
  )
}
