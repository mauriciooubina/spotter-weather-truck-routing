import type { FeatureCollection } from 'geojson'
import type { PlanResponse } from '../types'
import { RISK_COLOR, ROUTE_COLORS } from './risk'

export function routesToGeoJSON(plan: PlanResponse | null, selected: number): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: (plan?.routes ?? []).map((route, i) => ({
      type: 'Feature',
      geometry: route.geometry,
      properties: {
        index: i,
        color: ROUTE_COLORS[i % ROUTE_COLORS.length],
        selected: i === selected ? 1 : 0,
        recommended: i === plan?.recommended_index ? 1 : 0,
      },
    })),
  }
}

export function checkpointsToGeoJSON(plan: PlanResponse | null, selected: number): FeatureCollection {
  const route = plan?.routes[selected]
  return {
    type: 'FeatureCollection',
    features: (route?.checkpoints ?? []).map((c) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [c.lon, c.lat] },
      properties: { ...c, color: RISK_COLOR[c.risk] },
    })),
  }
}
