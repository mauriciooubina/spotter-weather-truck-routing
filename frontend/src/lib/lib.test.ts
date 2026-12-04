import { describe, expect, it } from 'vitest'
import { formatDuration, formatMiles, forecastLabel, toLocalInputValue } from './format'
import { heatmapToGeoJSON, WEIGHT_FLOOR, weightExpression } from './heatmap'
import { riskFromLevel } from './risk'
import { validateForm } from './validate'

const NOW = new Date('2026-12-04T12:00:00Z')
const ok = { originSelected: true, destinationSelected: true, load: '35000', departure: '2026-12-04T14:00' }

describe('validateForm', () => {
  it('accepts a valid form', () => {
    expect(validateForm(ok, NOW)).toEqual({})
  })
  it('requires selected places', () => {
    const errors = validateForm({ ...ok, originSelected: false, destinationSelected: false }, NOW)
    expect(errors.origin).toBeDefined()
    expect(errors.destination).toBeDefined()
  })
  it.each(['', 'abc', '0', '-5', '1.5', '80001'])('rejects load %j', (load) => {
    expect(validateForm({ ...ok, load }, NOW).load).toBeDefined()
  })
  it('accepts the 80,000 lb limit', () => {
    expect(validateForm({ ...ok, load: '80000' }, NOW).load).toBeUndefined()
  })
  it('rejects past and far-future departures', () => {
    expect(validateForm({ ...ok, departure: '2026-12-01T10:00' }, NOW).departure).toBeDefined()
    expect(validateForm({ ...ok, departure: '2026-12-20T10:00' }, NOW).departure).toBeDefined()
    expect(validateForm({ ...ok, departure: '' }, NOW).departure).toBeDefined()
  })
})

describe('heatmap helpers', () => {
  it('maps points to features with per-hour properties', () => {
    const fc = heatmapToGeoJSON({ start: 'x', hours: 3, points: [{ lat: 40, lon: -90, levels: [0, 2, 4], scores: [0, 0.5, 1] }] })
    expect(fc.features[0].geometry.coordinates).toEqual([-90, 40])
    expect(fc.features[0].properties).toEqual({ s0: 0, s1: 0.5, s2: 1 })
  })
  it('weight keeps a visible floor for calm weather', () => {
    const expr = JSON.stringify(weightExpression(5))
    expect(expr).toContain(`0,${WEIGHT_FLOOR},1,1`)
    expect(WEIGHT_FLOOR).toBeGreaterThan(0)
  })
  it('weight expression reads the property for the hour and clamps', () => {
    expect(JSON.stringify(weightExpression(12))).toContain('"s12"')
    expect(JSON.stringify(weightExpression(99))).toContain('"s48"')
    expect(JSON.stringify(weightExpression(-3))).toContain('"s0"')
  })
})

describe('formatting', () => {
  it('formats durations and miles', () => {
    expect(formatDuration(20.47)).toBe('20 h 28 min')
    expect(formatDuration(0.5)).toBe('30 min')
    expect(formatMiles(1005.4)).toBe('1,005 mi')
  })
  it('builds a datetime-local value', () => {
    expect(toLocalInputValue(new Date(2026, 11, 4, 9, 5))).toBe('2026-12-04T09:05')
  })
  it('labels forecast hours', () => {
    expect(forecastLabel('2026-12-04T12:00:00Z', 0)).toMatch(/^Now/)
    expect(forecastLabel('2026-12-04T12:00:00Z', 6)).toMatch(/^\+6 h/)
  })
  it('maps levels to risk names', () => {
    expect(riskFromLevel(0)).toBe('low')
    expect(riskFromLevel(4)).toBe('no_travel')
    expect(riskFromLevel(9)).toBe('no_travel')
  })
})
