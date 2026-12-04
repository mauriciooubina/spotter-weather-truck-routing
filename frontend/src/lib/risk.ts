import type { RiskName } from '../types'

export const RISK_ORDER: RiskName[] = ['low', 'moderate', 'high', 'severe', 'no_travel']

export const RISK_LABEL: Record<RiskName, string> = {
  low: 'Low',
  moderate: 'Moderate',
  high: 'High',
  severe: 'Severe',
  no_travel: 'No Travel',
}

export const RISK_COLOR: Record<RiskName, string> = {
  low: '#2e9d57',
  moderate: '#e2b100',
  high: '#f08a24',
  severe: '#d64545',
  no_travel: '#7a0019',
}

export const ROUTE_COLORS = ['#2563eb', '#7c3aed', '#0d9488']

export function riskFromLevel(level: number): RiskName {
  return RISK_ORDER[Math.min(Math.max(Math.round(level), 0), RISK_ORDER.length - 1)]
}
