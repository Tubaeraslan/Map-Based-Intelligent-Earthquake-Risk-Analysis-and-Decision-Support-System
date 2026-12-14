import { useEffect, useState } from 'react'
import { circleMarker, geoJSON } from 'leaflet'
import { GeoJSON, MapContainer, TileLayer, useMap } from 'react-leaflet'
import type { LatLngBoundsExpression, Path as LeafletPath } from 'leaflet'
import { osmLayerPath } from '../services/api'
import { useApiResource } from '../hooks/useApiResource'
import type {
  DistrictFilter,
  NeighborhoodFeatureCollection,
  NeighborhoodProperties,
  OSMFeatureCollection,
} from '../types'
import './RiskMap.css'
import 'leaflet/dist/leaflet.css'

export type MapLayerVisibility = {
  neighborhoods: boolean
  buildings: boolean
  hospitals: boolean
  fireStations: boolean
  roads: boolean
}

const initialCenter: LatLngBoundsExpression = [[40.94, 28.9], [41.09, 29.15]]

function MapFocus({
  district,
  collection,
}: {
  district: DistrictFilter
  collection: NeighborhoodFeatureCollection | null
}) {
  const map = useMap()
  useEffect(() => {
    const features = collection?.features.filter((feature) => district === 'İki ilçe' || feature.properties.district === district) ?? []
    if (!collection || !features.length) return
    const filteredCollection: NeighborhoodFeatureCollection = { ...collection, features }
    const bounds = geoJSON(filteredCollection).getBounds()
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [18, 18], maxZoom: 13 })
  }, [district, collection, map])
  return null
}

function MapSizeListener({ onChange }: { onChange: (bounds: [number, number, number, number]) => void }) {
  const map = useMap()
  useEffect(() => {
    const update = () => {
      map.invalidateSize({ animate: false })
      const bounds = map.getBounds()
      onChange([bounds.getWest(), bounds.getSouth(), bounds.getEast(), bounds.getNorth()])
    }

    update()
    const container = map.getContainer()
    const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(update)
    observer?.observe(container)
    map.on('moveend', update)
    window.addEventListener('resize', update)

    return () => {
      observer?.disconnect()
      map.off('moveend', update)
      window.removeEventListener('resize', update)
    }
  }, [map, onChange])
  return null
}

function RiskMap({
  district,
  neighborhoods,
  selectedNeighborhoodId,
  onNeighborhoodSelect,
  visibleLayers,
}: {
  district: DistrictFilter
  neighborhoods: NeighborhoodFeatureCollection | null
  neighborhoodsLoading?: boolean
  neighborhoodsError?: string | null
  selectedNeighborhoodId: string | null
  onNeighborhoodSelect: (id: string) => void
  visibleLayers?: MapLayerVisibility
}) {
  const [internalVisible] = useState<MapLayerVisibility>({
    neighborhoods: true,
    buildings: false,
    hospitals: false,
    fireStations: false,
    roads: false,
  })
  const [bounds, setBounds] = useState<[number, number, number, number] | null>(null)
  const visible = visibleLayers ?? internalVisible
  const buildingsPath = bounds && visible.buildings ? osmLayerPath('buildings', bounds) : null
  const hospitalsPath = bounds && visible.hospitals ? osmLayerPath('facilities', bounds, 'hospital') : null
  const fireStationsPath = bounds && visible.fireStations ? osmLayerPath('facilities', bounds, 'fire_station') : null
  const roadsPath = bounds && visible.roads ? osmLayerPath('roads', bounds) : null
  const buildings = useApiResource<OSMFeatureCollection>(buildingsPath)
  const hospitals = useApiResource<OSMFeatureCollection>(hospitalsPath)
  const fireStations = useApiResource<OSMFeatureCollection>(fireStationsPath)
  const roads = useApiResource<OSMFeatureCollection>(roadsPath)
  const selectedFeatures = neighborhoods?.features.filter((feature) => district === 'İki ilçe' || feature.properties.district === district) ?? []
  const selectedCollection = neighborhoods ? { ...neighborhoods, features: selectedFeatures } : null
  const scenarioThresholds = getScenarioThresholds(selectedFeatures)

  const drawNeighborhoods = (visible.neighborhoods && selectedFeatures.length > 0) ? (
    <GeoJSON
    key={`${district}-${selectedNeighborhoodId ?? 'none'}`}
    data={selectedCollection as NeighborhoodFeatureCollection}
      style={(feature) => {
        const properties = feature?.properties as NeighborhoodProperties | undefined
        const selected = properties?.id === selectedNeighborhoodId
        const scenario = properties?.scenario_2019
        const tone = scenario ? getScenarioTone(scenario.heavy_and_very_heavy_total, scenarioThresholds) : 'unavailable'
        return {
          color: selected ? '#ffffff' : getToneBorder(tone),
          weight: selected ? 3 : 1,
          fillColor: getToneFill(tone),
          fillOpacity: selected ? 0.72 : 0.58,
        }
      }}
      onEachFeature={(feature, layer) => {
        const properties = feature.properties as NeighborhoodProperties
        const id = properties.id
        const scenario = properties.scenario_2019
        const tone = scenario ? getScenarioTone(scenario.heavy_and_very_heavy_total, scenarioThresholds) : 'unavailable'
        const pathLayer = layer as LeafletPath
        layer.on({
          click: () => onNeighborhoodSelect(id),
          mouseover: () => {
            const selected = id === selectedNeighborhoodId
            pathLayer.setStyle({
              color: selected ? '#ffffff' : getToneBorder(tone),
              weight: selected ? 3 : 2,
              fillColor: getToneFill(tone),
              fillOpacity: selected ? 0.72 : 0.76,
            })
          },
          mouseout: () => {
            const selected = id === selectedNeighborhoodId
            pathLayer.setStyle({
              color: selected ? '#ffffff' : getToneBorder(tone),
              weight: selected ? 3 : 1,
              fillColor: getToneFill(tone),
              fillOpacity: selected ? 0.72 : 0.58,
            })
          },
        })
        const scenarioValue = scenario ? ` · Ağır + çok ağır model: ${scenario.heavy_and_very_heavy_total.toLocaleString('tr-TR')}` : ' · Senaryo verisi yok'
        layer.bindTooltip(`${properties.name} · ${properties.district}${scenarioValue}`, { sticky: true, direction: 'top' })
      }}
    />
  ) : null

  return (
    <div className="map-wrap">
      <MapContainer
        bounds={initialCenter}
        scrollWheelZoom
        className="leaflet-map"
        style={{ height: '100%', width: '100%', minHeight: '300px' }}
        zoomControl
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapSizeListener onChange={setBounds} />
        <MapFocus district={district} collection={neighborhoods} />
        {drawNeighborhoods}
        {visible.buildings && buildings.data && <GeoJSON data={buildings.data} style={{ color: '#b67a31', weight: 1, fillColor: '#d9a64e', fillOpacity: 0.35 }} />}
        {visible.hospitals && hospitals.data && <GeoJSON data={hospitals.data} pointToLayer={(_, latlng) => circleMarker(latlng, { radius: 5, color: '#fff', weight: 1.5, fillColor: '#bd5b50', fillOpacity: 0.95 })} style={{ color: '#bd5b50', weight: 2, fillColor: '#bd5b50', fillOpacity: 0.65 }} />}
        {visible.fireStations && fireStations.data && <GeoJSON data={fireStations.data} pointToLayer={(_, latlng) => circleMarker(latlng, { radius: 5, color: '#fff', weight: 1.5, fillColor: '#527b9a', fillOpacity: 0.95 })} style={{ color: '#527b9a', weight: 2, fillColor: '#527b9a', fillOpacity: 0.65 }} />}
        {visible.roads && roads.data && <GeoJSON data={roads.data} style={{ color: '#7c647e', weight: 2, opacity: 0.75 }} />}
      </MapContainer>
    </div>
  )
}

function getScenarioThresholds(features: NeighborhoodFeatureCollection['features']): [number, number, number] {
  const values = features
    .map((feature) => feature.properties.scenario_2019?.heavy_and_very_heavy_total)
    .filter((value): value is number => typeof value === 'number')
    .sort((left, right) => left - right)
  if (!values.length) return [0, 0, 0]
  const quartile = (index: number) => values[Math.min(values.length - 1, Math.max(0, Math.floor((values.length - 1) * index)))]
  return [quartile(0.25), quartile(0.5), quartile(0.75)]
}

function getScenarioTone(value: number, thresholds: [number, number, number]): 'low' | 'moderate' | 'high' | 'critical' {
  if (value > thresholds[2]) return 'critical'
  if (value > thresholds[1]) return 'high'
  if (value >= thresholds[0]) return 'moderate'
  return 'low'
}

function getToneFill(tone: 'low' | 'moderate' | 'high' | 'critical' | 'unavailable'): string {
  if (tone === 'critical') return '#ef5a67'
  if (tone === 'high') return '#e78a45'
  if (tone === 'moderate') return '#dfb94f'
  if (tone === 'low') return '#3ab68f'
  return '#66758c'
}

function getToneBorder(tone: 'low' | 'moderate' | 'high' | 'critical' | 'unavailable'): string {
  if (tone === 'critical') return '#ff8791'
  if (tone === 'high') return '#ffad73'
  if (tone === 'moderate') return '#f3d277'
  if (tone === 'low') return '#67d4b1'
  return '#8793a7'
}

export default RiskMap
