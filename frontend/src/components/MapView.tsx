import type { FeatureCollection, Point } from 'geojson'
import { useEffect, useMemo, useRef, useState } from 'react'
import { LngLatBounds, Map as MapLibreMap, NavigationControl, Popup, type GeoJSONSource } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { formatEta } from '../lib/format'
import { HEATMAP_COLOR_RAMP, heatmapToGeoJSON, weightExpression } from '../lib/heatmap'
import { checkpointsToGeoJSON, routesToGeoJSON } from '../lib/mapData'
import { RISK_LABEL } from '../lib/risk'
import type { Checkpoint, HeatmapResponse, PlanResponse } from '../types'

interface Props {
  plan: PlanResponse | null
  selected: number
  heatmap: HeatmapResponse | null
  hour: number
  showHeatmap: boolean
}

const STYLE_URL = 'https://tiles.openfreemap.org/styles/positron'
const EMPTY: FeatureCollection = { type: 'FeatureCollection', features: [] }

function popupContent(c: Checkpoint): HTMLElement {
  const root = document.createElement('div')
  root.className = 'popup'
  const title = document.createElement('strong')
  title.textContent = `Mile ${Math.round(c.mile)}: ${RISK_LABEL[c.risk]}`
  const lines = [
    `ETA ${formatEta(c.eta)}`,
    `Wind ${c.wind_mph} mph (gusts ${c.gust_mph})`,
    `Rain ${c.rain_in_hr} in/hr`,
    `Snow ${c.snow_in_hr} in/hr`,
    c.reason,
  ]
  root.append(title, ...lines.map((text) => Object.assign(document.createElement('div'), { textContent: text })))
  return root
}

export function MapView({ plan, selected, heatmap, hour, showHeatmap }: Props) {
  const container = useRef<HTMLDivElement>(null)
  const mapRef = useRef<MapLibreMap | null>(null)
  const [ready, setReady] = useState(false)

  // Memoized so selecting a card or moving the slider never rebuilds unrelated GeoJSON.
  const routesData = useMemo(() => routesToGeoJSON(plan, selected), [plan, selected])
  const checkpointData = useMemo(() => checkpointsToGeoJSON(plan, selected), [plan, selected])
  const heatData = useMemo(() => (heatmap ? heatmapToGeoJSON(heatmap) : EMPTY), [heatmap])

  useEffect(() => {
    if (!container.current) return
    const map = new MapLibreMap({ container: container.current, style: STYLE_URL, center: [-96, 38.5], zoom: 3.6 })
    mapRef.current = map
    map.addControl(new NavigationControl({ showCompass: false }), 'top-right')

    map.on('load', () => {
      map.addSource('heat', { type: 'geojson', data: EMPTY })
      map.addSource('routes', { type: 'geojson', data: EMPTY })
      map.addSource('checkpoints', { type: 'geojson', data: EMPTY })

      map.addLayer({
        id: 'heat',
        type: 'heatmap',
        source: 'heat',
        paint: {
          'heatmap-weight': weightExpression(0) as never,
          'heatmap-intensity': 0.3,
          // Radius doubles per zoom level, like the map itself, so each point always overlaps the
          // same number of neighbours: color depends on weather weight, not on zoom or grid density.
          'heatmap-radius': ['interpolate', ['exponential', 2], ['zoom'], 3, 12, 10, 1536],
          'heatmap-color': HEATMAP_COLOR_RAMP as never,
          'heatmap-opacity': 0.85,
        },
      })
      map.addLayer({
        id: 'routes-casing',
        type: 'line',
        source: 'routes',
        layout: { 'line-cap': 'round', 'line-join': 'round', 'line-sort-key': ['get', 'selected'] },
        paint: { 'line-color': '#fff', 'line-width': ['case', ['==', ['get', 'selected'], 1], 9, 6], 'line-opacity': 0.9 },
      })
      map.addLayer({
        id: 'routes',
        type: 'line',
        source: 'routes',
        layout: { 'line-cap': 'round', 'line-join': 'round', 'line-sort-key': ['get', 'selected'] },
        paint: {
          'line-color': ['get', 'color'],
          'line-width': ['case', ['==', ['get', 'selected'], 1], 6, 3.5],
          'line-opacity': ['case', ['==', ['get', 'selected'], 1], 1, 0.6],
        },
      })
      map.addLayer({
        id: 'checkpoints',
        type: 'circle',
        source: 'checkpoints',
        paint: {
          'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 3.5, 8, 7],
          'circle-color': ['get', 'color'],
          'circle-stroke-color': '#fff',
          'circle-stroke-width': 1.5,
        },
      })

      map.on('click', 'checkpoints', (e) => {
        const feature = e.features?.[0]
        if (!feature) return
        const props = feature.properties as unknown as Checkpoint
        new Popup({ offset: 10, maxWidth: '260px' })
          .setLngLat((feature.geometry as Point).coordinates as [number, number])
          .setDOMContent(popupContent(props))
          .addTo(map)
      })
      map.on('mouseenter', 'checkpoints', () => (map.getCanvas().style.cursor = 'pointer'))
      map.on('mouseleave', 'checkpoints', () => (map.getCanvas().style.cursor = ''))
      setReady(true)
    })

    return () => {
      map.remove()
      mapRef.current = null
      setReady(false)
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    if (ready && map) (map.getSource('routes') as GeoJSONSource).setData(routesData)
  }, [ready, routesData])

  useEffect(() => {
    const map = mapRef.current
    if (ready && map) (map.getSource('checkpoints') as GeoJSONSource).setData(checkpointData)
  }, [ready, checkpointData])

  // Only a new plan moves the camera, not a card selection.
  useEffect(() => {
    if (!ready || !plan) return
    const bounds = new LngLatBounds()
    plan.routes.forEach((r) => r.geometry.coordinates.forEach((c) => bounds.extend(c)))
    mapRef.current?.fitBounds(bounds, { padding: 60, duration: 800 })
  }, [ready, plan])

  // Heatmap data is loaded once per plan; the slider never touches it.
  useEffect(() => {
    const map = mapRef.current
    if (ready && map) (map.getSource('heat') as GeoJSONSource).setData(heatData)
  }, [ready, heatData])

  // The slider only changes which property drives the heatmap weight (GPU re-render, no data work).
  useEffect(() => {
    if (ready) mapRef.current?.setPaintProperty('heat', 'heatmap-weight', weightExpression(hour) as never)
  }, [ready, hour])

  useEffect(() => {
    if (ready) mapRef.current?.setLayoutProperty('heat', 'visibility', showHeatmap ? 'visible' : 'none')
  }, [ready, showHeatmap])

  return <div ref={container} className="map" />
}
