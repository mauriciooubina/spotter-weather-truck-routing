import { forecastLabel } from '../lib/format'
import { HEATMAP_LEGEND, HEATMAP_MAX_HOUR } from '../lib/heatmap'

interface Props {
  start: string | null
  hour: number
  loading: boolean
  error: string | null
  visible: boolean
  onHour: (hour: number) => void
  onVisible: (visible: boolean) => void
}

export function HeatmapControl({ start, hour, loading, error, visible, onHour, onVisible }: Props) {
  return (
    <div className="heat-control">
      <div className="heat-top">
        <strong>Weather heatmap</strong>
        <label className="toggle">
          <input type="checkbox" checked={visible} onChange={(e) => onVisible(e.target.checked)} /> Show
        </label>
      </div>
      <input
        type="range"
        min={0}
        max={HEATMAP_MAX_HOUR}
        step={1}
        value={hour}
        disabled={!start}
        aria-label="Forecast hour"
        onChange={(e) => onHour(Number(e.target.value))}
      />
      <div className="heat-label">
        {error ? <span className="error">{error}</span> : loading ? 'Loading forecast...' : start ? forecastLabel(start, hour) : 'Plan a trip to see the forecast'}
      </div>
      <div className="legend">
        {HEATMAP_LEGEND.map((l) => (
          <span key={l.label}>
            <i style={{ background: l.color }} />
            {l.label}
          </span>
        ))}
      </div>
    </div>
  )
}
