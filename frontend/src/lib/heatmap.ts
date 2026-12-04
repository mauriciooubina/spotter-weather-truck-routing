import type { FeatureCollection, Point } from 'geojson'
import type { HeatmapResponse } from '../types'

export const HEATMAP_MAX_HOUR = 48

const propName = (hour: number) => `l${hour}`

/** One feature per grid point carrying its risk level (0-4) for every forecast hour: l0..l48. */
export function heatmapToGeoJSON(data: HeatmapResponse): FeatureCollection<Point> {
  return {
    type: 'FeatureCollection',
    features: data.points.map((p) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [p.lon, p.lat] },
      properties: Object.fromEntries(p.levels.map((level, hour) => [propName(hour), level])),
    })),
  }
}

/**
 * Paint expression for `heatmap-weight` at a forecast hour. Changing the hour only swaps
 * which property is read, so the GPU re-renders the same geometry: no refetch, no setData.
 */
export function weightExpression(hour: number): unknown[] {
  const h = Math.min(Math.max(Math.round(hour), 0), HEATMAP_MAX_HOUR)
  return ['interpolate', ['linear'], ['coalesce', ['get', propName(h)], 0], 0, 0, 1, 0.3, 2, 0.55, 3, 0.8, 4, 1]
}

export const HEATMAP_COLOR_RAMP: unknown[] = [
  'interpolate',
  ['linear'],
  ['heatmap-density'],
  0, 'rgba(46,157,87,0)',
  0.15, 'rgba(46,157,87,0.45)',
  0.35, 'rgba(226,177,0,0.65)',
  0.6, 'rgba(240,138,36,0.8)',
  0.8, 'rgba(214,69,69,0.88)',
  1, 'rgba(122,0,25,0.95)',
]

export const HEATMAP_LEGEND = [
  { label: 'Calm', color: 'rgba(46,157,87,0.6)' },
  { label: 'Moderate', color: 'rgba(226,177,0,0.8)' },
  { label: 'High', color: 'rgba(240,138,36,0.9)' },
  { label: 'Severe', color: 'rgba(214,69,69,0.95)' },
  { label: 'No Travel', color: 'rgba(122,0,25,1)' },
]
