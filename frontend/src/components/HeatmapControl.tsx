import { forecastLabel } from '../lib/format'
import { HEATMAP_MAX_HOUR, LEGEND_GRADIENT } from '../lib/heatmap'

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
        <div className="gradient" style={{ background: LEGEND_GRADIENT }} />
        <div className="gradient-labels"><span>Calm</span><span>No Travel</span></div>
        <p className="legend-note">Share of the No Travel threshold (wind 55 mph · rain 1 in/hr · snow 3 in/hr)</p>
      </div>
    </div>
  )
}
