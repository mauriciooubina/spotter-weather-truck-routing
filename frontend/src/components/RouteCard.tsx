import { formatDuration, formatEta, formatMiles } from '../lib/format'
import { RISK_COLOR, RISK_LABEL, RISK_ORDER, ROUTE_COLORS } from '../lib/risk'
import type { PlannedRoute } from '../types'

interface Props {
  index: number
  route: PlannedRoute
  recommended: boolean
  selected: boolean
  explanation?: string
  onSelect: () => void
}

export function RouteCard({ index, route, recommended, selected, explanation, onSelect }: Props) {
  const { miles_by_level: miles, avg_risk } = route.summary
  const total = route.distance_mi || 1
  return (
    <button type="button" className={`card ${selected ? 'selected' : ''}`} onClick={onSelect} aria-pressed={selected}>
      <div className="card-head">
        <span className="swatch" style={{ background: ROUTE_COLORS[index % ROUTE_COLORS.length] }} />
        <strong>Route {index + 1}</strong>
        {recommended && <span className="badge">Recommended</span>}
      </div>
      <div className="stats">
        <span>{formatMiles(route.distance_mi)}</span>
        <span>{formatDuration(route.duration_h)}</span>
        <span>Arrive {formatEta(route.arrival)}</span>
      </div>
      <div className="bar" role="img" aria-label="Miles by risk level">
        {RISK_ORDER.map((r) =>
          miles[r] > 0 ? <span key={r} style={{ width: `${(miles[r] / total) * 100}%`, background: RISK_COLOR[r] }} /> : null,
        )}
      </div>
      <ul className="levels">
        {RISK_ORDER.map((r) => (
          <li key={r} className={miles[r] === 0 ? 'zero' : ''}>
            <i style={{ background: RISK_COLOR[r] }} />
            {RISK_LABEL[r]} {Math.round(miles[r])} mi
          </li>
        ))}
      </ul>
      <div className="avg">Average risk {avg_risk.toFixed(2)} / 4</div>
      {recommended && explanation && <p className="why">{explanation}</p>}
    </button>
  )
}
