export type RiskName = 'low' | 'moderate' | 'high' | 'severe' | 'no_travel'

export interface Place {
  label: string
  lat: number
  lon: number
}

export interface Checkpoint {
  mile: number
  lat: number
  lon: number
  eta: string
  wind_mph: number
  gust_mph: number
  rain_in_hr: number
  snow_in_hr: number
  risk: RiskName
  risk_level: number
  reason: string
}

export interface RouteSummary {
  miles_by_level: Record<RiskName, number>
  avg_risk: number
  max_risk: RiskName
}

export interface PlannedRoute {
  geometry: { type: 'LineString'; coordinates: [number, number][] }
  distance_mi: number
  duration_h: number
  arrival: string
  checkpoints: Checkpoint[]
  summary: RouteSummary
}

export interface PlanResponse {
  routes: PlannedRoute[]
  recommended_index: number
  explanation: string
  notice: string | null
  truck_time_factor: number
}

export interface HeatmapPoint {
  lat: number
  lon: number
  levels: number[]
  /** Continuous 0-1 severity per hour (share of the No Travel threshold). */
  scores: number[]
}

export interface HeatmapResponse {
  start: string
  hours: number
  points: HeatmapPoint[]
}

export interface PlanRequest {
  origin: Place
  destination: Place
  departure: string
  load_lbs: number
  checkpoint_miles: 10 | 25 | 50
}
