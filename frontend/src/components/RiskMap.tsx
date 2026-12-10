import { useEffect } from 'react'
import { CircleMarker, MapContainer, TileLayer, useMap, useMapEvents } from 'react-leaflet'
import type { LatLng } from 'leaflet'
import type { District, PointSelection } from '../types'
import 'leaflet/dist/leaflet.css'

const districtCenters: Record<Exclude<District, 'İki ilçe'>, [number, number]> = {
  Kadıköy: [40.9907, 29.0294],
  Üsküdar: [41.0234, 29.0151],
}

function MapFocus({ district }: { district: District }) {
  const map = useMap()
  useEffect(() => {
    if (district === 'İki ilçe') {
      map.setView([41.0068, 29.024], 12)
    } else {
      map.setView(districtCenters[district], 13)
    }
  }, [district, map])
  return null
}

function MapClick({ onSelect }: { onSelect: (point: PointSelection) => void }) {
  useMapEvents({
    click(event: { latlng: LatLng }) {
      onSelect({ lat: event.latlng.lat, lng: event.latlng.lng })
    },
  })
  return null
}

function RiskMap({
  district,
  selectedPoint,
  onPointSelect,
}: {
  district: District
  selectedPoint: PointSelection | null
  onPointSelect: (point: PointSelection) => void
}) {
  return (
    <div className="map-wrap">
      <MapContainer center={[41.0068, 29.024]} zoom={12} scrollWheelZoom className="leaflet-map" zoomControl>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapFocus district={district} />
        <MapClick onSelect={onPointSelect} />
        {selectedPoint && (
          <CircleMarker
            center={[selectedPoint.lat, selectedPoint.lng]}
            radius={7}
            pathOptions={{ color: '#ffffff', weight: 3, fillColor: '#168c82', fillOpacity: 1 }}
          />
        )}
      </MapContainer>
      <div className="map-selection-hint"><span className="map-pin-symbol" />Haritada bir nokta seçin</div>
      {selectedPoint && (
        <div className="map-point-card">
          <span><span className="map-pin-symbol" />Seçilen nokta</span>
          <strong>{selectedPoint.lat.toFixed(4)}° N, {selectedPoint.lng.toFixed(4)}° E</strong>
        </div>
      )}
    </div>
  )
}

export default RiskMap