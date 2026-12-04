import type { FeatureCollection, Point } from 'geojson'
import type { HeatmapResponse } from '../types'

export const HEATMAP_MAX_HOUR = 48

/** Even calm weather keeps a faint, continuous band along the corridor. */
export const WEIGHT_FLOOR = 0.12

const propName = (hour: number) => `s${hour}`

/** One feature per grid point carrying its 0-1 hazard score for every forecast hour: s0..s48. */
export function heatmapToGeoJSON(data: HeatmapResponse): FeatureCollection<Point> {
  return {
    type: 'FeatureCollection',
    features: data.points.map((p) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [p.lon, p.lat] },
      properties: Object.fromEntries(p.scores.map((score, hour) => [propName(hour), score])),
    })),
  }
}

/**
 * Paint expression for `heatmap-weight` at a forecast hour. Changing the hour only swaps
 * which property is read, so the GPU re-renders the same geometry: no refetch, no setData.
 */
export function weightExpression(hour: number): unknown[] {
  const h = Math.min(Math.max(Math.round(hour), 0), HEATMAP_MAX_HOUR)
  return ['interpolate', ['linear'], ['coalesce', ['get', propName(h)], 0], 0, WEIGHT_FLOOR, 1, 1]
}

/** Density is mostly driven by weather weight: ~0.12 (calm) up to ~1 (No Travel). */
export const HEATMAP_COLOR_RAMP: unknown[] = [
  'interpolate',
  ['linear'],
  ['heatmap-density'],
  0, 'rgba(46,157,87,0)',
  0.1, 'rgba(46,157,87,0.35)',
  0.25, 'rgba(46,157,87,0.5)',
  0.4, 'rgba(226,177,0,0.7)',
  0.6, 'rgba(240,138,36,0.8)',
  0.8, 'rgba(214,69,69,0.88)',
  1, 'rgba(122,0,25,0.95)',
]

export const LEGEND_GRADIENT =
  'linear-gradient(90deg, rgba(46,157,87,0.7), rgba(226,177,0,0.85) 40%, rgba(240,138,36,0.9) 60%, rgba(214,69,69,0.95) 80%, rgba(122,0,25,1))'
