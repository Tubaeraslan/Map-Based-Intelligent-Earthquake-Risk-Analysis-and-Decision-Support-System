import { useState } from 'react'
import { afadPointPath, neighborhoodDetailPath } from '../services/api'
import { useApiResource } from '../hooks/useApiResource'
import type { AfadPointSample, NeighborhoodFeature } from '../types'

function NumberValue({ value, digits = 1 }: { value: number; digits?: number }) {
  return <>{value.toLocaleString('tr-TR', { maximumFractionDigits: digits })}</>
}

function NeighborhoodDetails({ neighborhoodId }: { neighborhoodId: string | null }) {
  const detail = useApiResource<NeighborhoodFeature>(neighborhoodId ? neighborhoodDetailPath(neighborhoodId) : null)
  const [afadRequestedFor, setAfadRequestedFor] = useState<string | null>(null)
  const [afadAttempt, setAfadAttempt] = useState(0)
  const afadPath = neighborhoodId && afadRequestedFor === neighborhoodId
    ? `${afadPointPath(neighborhoodId)}?attempt=${afadAttempt}`
    : null
  const afadSample = useApiResource<AfadPointSample>(afadPath)
  if (!neighborhoodId) {
    return <section className="panel neighborhood-details empty-details"><div className="panel-kicker">MAHALLE BİLGİSİ</div><h2>Haritadan mahalle seçin</h2><p>Seçilen alanın nüfus, kaynak metrikleri ve varsa tarihsel senaryo bilgileri burada gösterilir.</p></section>
  }
  if (detail.status === 'loading') return <section className="panel neighborhood-details"><div className="panel-kicker">MAHALLE BİLGİSİ</div><p className="resource-message">Mahalle ayrıntıları yükleniyor...</p></section>
  if (detail.status === 'error') return <section className="panel neighborhood-details" role="alert"><div className="panel-kicker">MAHALLE BİLGİSİ</div><h2>Ayrıntı alınamadı</h2><p className="resource-error">{detail.error}</p></section>
  if (!detail.data) return null

  const properties = detail.data.properties
  const metrics = properties.metrics
  const scenario = properties.scenario_2019
  return (
    <section className="panel neighborhood-details">
      <div className="panel-kicker">SEÇİLİ MAHALLE · {properties.district.toLocaleUpperCase('tr-TR')}</div>
      <h2>{properties.name}</h2>
      <p className="neighborhood-id">Kod {properties.municipality_code}</p>
      <div className="detail-grid">
        <DetailValue label="2025 nüfusu" value={<NumberValue value={properties.population_2025} digits={0} />} />
        <DetailValue label="Alan" value={<><NumberValue value={properties.area_km2} /> km²</>} />
        <DetailValue label="Yoğunluk" value={<><NumberValue value={properties.population_per_km2} digits={0} /> kişi/km²</>} />
      </div>
      <div className="detail-source">Nüfus: {properties.population_source}<br />Sınır: {properties.geometry_source}</div>
      {metrics && <>
        <div className="detail-section-heading">Kaynaklı mahalle metrikleri</div>
        <div className="detail-grid">
          <DetailValue label="OSM bina (mahalleye atanmış)" value={<NumberValue value={metrics.osm_building_count_unique} digits={0} />} />
          <DetailValue label="Bina / km²" value={<NumberValue value={metrics.osm_buildings_per_km2} />} />
          <DetailValue label="Hastane yol mesafesi proxy" value={metrics.hospital_road_proxy_km === null ? 'Veri yok' : <>{<NumberValue value={metrics.hospital_road_proxy_km} />} km</>} />
          <DetailValue label="İtfaiye yol mesafesi proxy" value={metrics.fire_station_road_proxy_km === null ? 'Veri yok' : <>{<NumberValue value={metrics.fire_station_road_proxy_km} />} km</>} />
        </div>
        <div className="detail-source">Yol durumu: {metrics.road_status} · AFAD tehlike durumu: {metrics.afad_hazard_status}<br />Kaynak: {metrics.building_data_source}</div>
      </>}
      {!metrics && <p className="unavailable-note">Bu mahalle için ek metrik verisi yok.</p>}
      <div className="afad-point-block">
        <div className="detail-section-heading">AFAD TDTH · En büyük yer ivmesi (PGA_475)</div>
        <p className="afad-point-description">
          DD-2 / 475 yıl dönüş periyodu parametresi, mahalle sınırlarının içindeki tek bir temsil
          noktası için sorgulanır. Mahalle ortalaması veya mahalle risk puanı değildir.
        </p>
        {afadRequestedFor !== properties.id && (
          <button
            className="afad-query-button"
            onClick={() => setAfadRequestedFor(properties.id)}
          >
            Temsil noktası için AFAD değerini sorgula
          </button>
        )}
        {afadRequestedFor === properties.id && afadSample.status === 'loading' && (
          <p className="resource-message">AFAD TDTH nokta değeri sorgulanıyor...</p>
        )}
        {afadRequestedFor === properties.id && afadSample.status === 'error' && (
          <div>
            <p className="resource-error" role="alert">{afadSample.error}</p>
            <button
              className="afad-query-button"
              onClick={() => setAfadAttempt((attempt) => attempt + 1)}
            >
              Tekrar dene
            </button>
          </div>
        )}
        {afadRequestedFor === properties.id && afadSample.status === 'success' && afadSample.data && (
          <div className="afad-point-result">
            <strong>{afadSample.data.value.toLocaleString('tr-TR', { maximumFractionDigits: 3 })} {afadSample.data.unit}</strong>
            <p>
              {afadSample.data.parameter} · DD-2 / 475 yıl · {afadSample.data.latitude.toFixed(5)}, {afadSample.data.longitude.toFixed(5)}
            </p>
            {(afadSample.data.afad_address_district || afadSample.data.afad_address_neighborhood) && (
              <p>
                AFAD adres yanıtı: {[afadSample.data.afad_address_district, afadSample.data.afad_address_neighborhood].filter(Boolean).join(' · ')}
              </p>
            )}
            <p className="afad-point-disclaimer">
              {afadSample.data.disclaimer} Sorgu: {new Date(afadSample.data.queried_at).toLocaleString('tr-TR')}.
            </p>
            <a href={afadSample.data.source_url} target="_blank" rel="noreferrer">AFAD TDTH kaynağını aç</a>
          </div>
        )}
      </div>
      {scenario && <div className="scenario-block">
        <div className="detail-section-heading">{scenario.year} tarihsel senaryo · Mw {scenario.magnitude.toLocaleString('tr-TR')}</div>
        <p className="scenario-title">{scenario.title} · {scenario.time_of_day}</p>
        <div className="detail-grid">
          <DetailValue label="Ağır / çok ağır bina (model)" value={<NumberValue value={scenario.heavy_and_very_heavy_total} digits={0} />} />
          <DetailValue label="Gece can kaybı (model)" value={<NumberValue value={scenario.night_deaths} digits={0} />} />
          <DetailValue label="Ağır yaralı (model)" value={<NumberValue value={scenario.severe_injuries} digits={0} />} />
          <DetailValue label="Geçici barınma (model)" value={<NumberValue value={scenario.temporary_shelter} digits={0} />} />
        </div>
        <p className="scenario-disclaimer">{scenario.disclaimer} Kaynak durumu: {scenario.source_status}.</p>
        <a className="scenario-source-link" href={scenario.source_url} target="_blank" rel="noreferrer">{scenario.source_attribution} · Kaynağı aç</a>
      </div>}
      {!scenario && <p className="unavailable-note">Bu mahalle için 2019 senaryo verisi yok.</p>}
    </section>
  )
}

function DetailValue({ label, value }: { label: string; value: React.ReactNode }) {
  return <div className="detail-value"><span>{label}</span><strong>{value}</strong></div>
}

export default NeighborhoodDetails
