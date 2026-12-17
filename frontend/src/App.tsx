import { useState } from 'react'
import RiskMap, { type MapLayerVisibility } from './components/RiskMap'
import NeighborhoodDetails from './components/NeighborhoodDetails'
import PriorityIndexPanel from './components/PriorityIndexPanel'
import PriorityIndexReport from './components/PriorityIndexReport'
import { healthPath, neighborhoodsPath } from './services/api'
import { useApiResource } from './hooks/useApiResource'
import type { DistrictFilter, HealthResponse, NeighborhoodFeature, NeighborhoodFeatureCollection, Page, Scenario2019 } from './types'
import './App.css'

type NavigationItem = { id: Page; label: string; icon: string; short: string }

const navigation: NavigationItem[] = [
  { id: 'Interactive Map', label: 'Etkileşimli harita', icon: 'map', short: 'HARİTA' },
  { id: 'Risk Analysis', label: 'Risk analizi', icon: 'pulse', short: 'ANALİZ' },
  { id: 'Scenario Analysis', label: 'Senaryo analizi', icon: 'scenario', short: 'SENARYO' },
  { id: 'Neighborhoods', label: 'Mahalleler', icon: 'neighborhood', short: 'ENVANTER' },
  { id: 'OSM Layers', label: 'OSM katmanları', icon: 'layers', short: 'KATMANLAR' },
  { id: 'Reports', label: 'Raporlar', icon: 'report', short: 'RAPOR' },
]

function Icon({ name, size = 17 }: { name: string; size?: number }) {
  const paths: Record<string, React.ReactNode> = {
    map: <><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3z" /><path d="M9 3v15m6-12v15" /></>,
    pulse: <><path d="M3 12h4l3-8 4 16 3-8h4" /></>,
    scenario: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /><path d="M7 3.8 5 5m12-1.2L19 5" /></>,
    neighborhood: <><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z" /><path d="M9 21v-7h6v7" /></>,
    layers: <><path d="m12 3 9 5-9 5-9-5 9-5Z" /><path d="m3 12 9 5 9-5m-18 5 9 5 9-5" /></>,
    report: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6M8 13h8m-8 4h8" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
    pin: <><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" /><circle cx="12" cy="10" r="2" /></>,
    chevron: <path d="m9 18 6-6-6-6" />,
    arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
    database: <><ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" /></>,
    info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v5m0-8h.01" /></>,
    close: <><path d="m18 6-12 12M6 6l12 12" /></>,
    refresh: <><path d="M20 7v5h-5M4 17v-5h5" /><path d="M5.6 9a7 7 0 0 1 11.6-2L20 12M4 12l2.8 5a7 7 0 0 0 11.6-2" /></>,
  }
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>
}

function App() {
  const [page, setPage] = useState<Page>('Interactive Map')
  const [district, setDistrict] = useState<DistrictFilter>('İki ilçe')
  const [selectedNeighborhoodId, setSelectedNeighborhoodId] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [mapVisibility, setMapVisibility] = useState<MapLayerVisibility>({ neighborhoods: true, buildings: false, hospitals: false, fireStations: false, roads: false })
  const neighborhoods = useApiResource<NeighborhoodFeatureCollection>(neighborhoodsPath(district === 'İki ilçe' ? undefined : district))
  const health = useApiResource<HealthResponse>(healthPath)
  const features = neighborhoods.data?.features ?? []
  const filteredFeatures = features.filter((feature) => {
    const normalized = search.trim().toLocaleLowerCase('tr-TR')
    return !normalized || `${feature.properties.name} ${feature.properties.district} ${feature.properties.municipality_code}`.toLocaleLowerCase('tr-TR').includes(normalized)
  })
  const metricFeatures = features.filter((feature) => feature.properties.metrics !== null)
  const scenarioRows = features.flatMap((feature) => feature.properties.scenario_2019 ? [feature.properties.scenario_2019] : [])
  const totalPopulation = sum(features, (feature) => feature.properties.population_2025)
  const assignedBuildings = sum(features, (feature) => feature.properties.metrics?.osm_building_count_unique ?? 0)
  const scenarioTotals = getScenarioTotals(scenarioRows)
  const title = getPageTitle(page)
  const pageDescription = getPageDescription(page)

  const changeDistrict = (value: DistrictFilter) => {
    setDistrict(value)
    setSelectedNeighborhoodId(null)
  }

  const selectNeighborhood = (feature: NeighborhoodFeature) => {
    setSelectedNeighborhoodId(feature.properties.id)
    setPage('Interactive Map')
  }

  const selectSearchResult = (value: string) => {
    setSearch(value)
    const selected = features.find((feature) => `${feature.properties.name} · ${feature.properties.district}` === value)
    if (selected) selectNeighborhood(selected)
  }

  return (
    <div className="intel-shell">
      <aside className="sidebar">
        <a className="brand" href="#map" onClick={() => setPage('Interactive Map')} aria-label="Deprem Atlası harita görünümü">
          <span className="brand-mark"><Icon name="pulse" size={20} /></span>
          <span className="brand-copy"><strong>DEPREM ATLASI</strong><small>EARTHQUAKE INTELLIGENCE</small></span>
        </a>
        <div className="sidebar-label">ÇALIŞMA ALANI <span>01</span></div>
        <nav className="main-nav" aria-label="Ana gezinme">
          {navigation.map((item, index) => (
            <button key={item.id} aria-current={page === item.id ? 'page' : undefined} className={`nav-item ${page === item.id ? 'active' : ''}`} onClick={() => setPage(item.id)}>
              <Icon name={item.icon} size={17} /><span>{item.label}</span><small>{String(index + 1).padStart(2, '0')}</small>
            </button>
          ))}
        </nav>
        <div className="sidebar-foot">
          <div className="connection-label"><span className={`connection-dot ${health.status === 'success' ? 'online' : health.status === 'error' ? 'offline' : ''}`} />{health.status === 'success' ? 'Veri bağlantısı aktif' : health.status === 'error' ? 'Veri bağlantı hatası' : 'Veri kontrol ediliyor'}</div>
          <div className="sidebar-version"><span>ARAŞTIRMA ORTAMI</span><strong>İstanbul · Türkiye</strong></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <nav className="top-nav" aria-label="Üst gezinme"><button className={page === 'Interactive Map' ? 'active' : ''} onClick={() => setPage('Interactive Map')}><Icon name="map" size={14} />Harita</button><button className={page === 'Risk Analysis' ? 'active' : ''} onClick={() => setPage('Risk Analysis')}><Icon name="pulse" size={14} />Analiz</button><button className={page === 'Scenario Analysis' ? 'active' : ''} onClick={() => setPage('Scenario Analysis')}><Icon name="scenario" size={14} />Senaryo</button></nav>
          <div className="topbar-controls">
            <label className="location-select"><Icon name="pin" size={14} /><select aria-label="İlçe seçimi" value={district} onChange={(event) => changeDistrict(event.target.value as DistrictFilter)}><option>İki ilçe</option><option>Kadıköy</option><option>Üsküdar</option></select><Icon name="chevron" size={12} /></label>
            <label className="neighborhood-search"><Icon name="search" size={15} /><input list="neighborhood-options" value={search} onChange={(event) => selectSearchResult(event.target.value)} placeholder="Mahalle ara" aria-label="Mahalle ara" /><datalist id="neighborhood-options">{features.map((feature) => <option key={feature.properties.id} value={`${feature.properties.name} · ${feature.properties.district}`} />)}</datalist></label>
            <span className={`api-state ${health.status === 'success' ? 'online' : health.status === 'error' ? 'offline' : ''}`}><i />{health.status === 'success' ? 'CANLI VERİ' : health.status === 'error' ? 'VERİ BAĞLANTISI HATASI' : 'VERİ BAĞLANIYOR'}</span>
          </div>
        </header>

        <div className="page-content">
          <section className="page-heading">
            <div className="heading-copy"><div className="eyebrow"><span className="eyebrow-mark" />İSTANBUL · KADIKÖY & ÜSKÜDAR</div><h1>{title}</h1><p>{pageDescription}</p></div>
            <div className="heading-meta"><span className="meta-label">ARAŞTIRMA BÖLGESİ</span><strong>40.94°–41.09° N <span>·</span> 28.90°–29.15° E</strong></div>
          </section>

          {health.status === 'error' && <section className="api-banner error" role="alert"><span className="api-banner-icon"><Icon name="close" size={15} /></span><div><strong>Veri bağlantısı kurulamadı</strong><span>Veri kaynağı şu anda yanıt vermiyor.</span></div></section>}
          {neighborhoods.status === 'error' && <section className="api-banner error" role="alert"><span className="api-banner-icon"><Icon name="close" size={15} /></span><div><strong>Mahalle verisi yüklenemedi</strong><span>Mahalle ve mahalle ölçütleri şu anda yüklenemiyor.</span></div></section>}
          {neighborhoods.status === 'loading' && <section className="api-banner loading" role="status"><span className="loading-pulse" />Mahalle geometrileri ve göstergeler güncel veri kaynağından yükleniyor</section>}
          {neighborhoods.status === 'success' && neighborhoods.data?.features.length === 0 && <section className="api-banner empty" role="status">Seçili bölge için mahalle verisi bulunamadı.</section>}

          {page === 'Interactive Map' && <InteractiveMapPage district={district} collection={neighborhoods.data} loading={neighborhoods.status === 'loading'} error={neighborhoods.error} selectedId={selectedNeighborhoodId} onSelect={setSelectedNeighborhoodId} onNavigate={setPage} mapVisibility={mapVisibility} onMapVisibilityChange={setMapVisibility} totals={{ population: totalPopulation, buildings: assignedBuildings, metricCoverage: metricFeatures.length, scenarioCoverage: scenarioRows.length, neighborhoodCount: features.length }} scenarioTotals={scenarioTotals} />}
          {page === 'Risk Analysis' && <RiskAnalysisPage features={features} loading={neighborhoods.status === 'loading'} onSelect={selectNeighborhood} />}
          {page === 'Scenario Analysis' && <ScenarioAnalysisPage collection={neighborhoods.data} totals={scenarioTotals} />}
          {page === 'Neighborhoods' && <NeighborhoodsPage features={filteredFeatures} loading={neighborhoods.status === 'loading'} search={search} onSelect={selectNeighborhood} />}
          {page === 'OSM Layers' && <OSMLayersPage district={district} setDistrict={changeDistrict} collection={neighborhoods.data} loading={neighborhoods.status === 'loading'} error={neighborhoods.error} selectedId={selectedNeighborhoodId} onSelect={setSelectedNeighborhoodId} mapVisibility={mapVisibility} />}
          {page === 'Reports' && <ReportsPage collection={neighborhoods.data} />}

          <footer className="page-footer"><span>DEPREM ATLASI <i /> AKADEMİK KARAR DESTEK ÇALIŞMASI</span><span>Kaynak metrikleri · Tarihsel senaryo ayrı sunulur</span></footer>
        </div>
      </main>
    </div>
  )
}

function InteractiveMapPage({ district, collection, loading, error, selectedId, onSelect, onNavigate, mapVisibility, onMapVisibilityChange, totals, scenarioTotals }: {
  district: DistrictFilter
  collection: NeighborhoodFeatureCollection | null
  loading: boolean
  error: string | null
  selectedId: string | null
  onSelect: (id: string) => void
  onNavigate: (page: Page) => void
  mapVisibility: MapLayerVisibility
  onMapVisibilityChange: (visibility: MapLayerVisibility) => void
  totals: { population: number; buildings: number; metricCoverage: number; scenarioCoverage: number; neighborhoodCount: number }
  scenarioTotals: ScenarioTotals
}) {
  return <>
    <section className="stat-grid" aria-label="Veri kapsamı">
      <MetricCard label="MAHALLE GEOMETRİSİ" value={formatNumber(totals.neighborhoodCount)} unit="mahalle" detail="Mahalle sınır koleksiyonu" icon="neighborhood" accent="violet" />
      <MetricCard label="2025 NÜFUSU" value={formatNumber(totals.population)} unit="kişi" detail="Mahalle nüfuslarının toplamı" icon="pulse" accent="blue" />
      <MetricCard label="OSM BİNA SAYIMI" value={formatNumber(totals.buildings)} unit="bina" detail={`${totals.metricCoverage} mahallede kayıtlı metrik`} icon="layers" accent="amber" />
      <MetricCard label="2019 SENARYO VERİSİ" value={`${totals.scenarioCoverage} / ${totals.neighborhoodCount}`} unit="mahalle" detail="Tarihsel model · güncel risk skoru değil" icon="scenario" accent="red" />
    </section>

    <section className="map-workspace">
      <MapToolsPanel visibility={mapVisibility} onChange={onMapVisibilityChange} />
      <div className="map-column">
        <div className="section-bar"><div><span className="section-index">01</span><div><span className="section-kicker">COĞRAFİ İSTİHBARAT</span><h2>Mahalle haritası</h2></div></div><div className="map-live-state"><span className="live-dot" />{loading ? 'VERİ YÜKLENİYOR' : error ? 'VERİ HATASI' : `${totals.neighborhoodCount} SINIR YÜKLENDİ`}</div></div>
        <div className="map-frame"><RiskMap district={district} neighborhoods={collection} neighborhoodsLoading={loading} neighborhoodsError={error} selectedNeighborhoodId={selectedId} onNeighborhoodSelect={onSelect} visibleLayers={mapVisibility} /></div>
        <div className="map-footer"><div className="map-legend-group"><div className="map-legend"><span><i className="legend-line boundary" />Mahalle sınırları</span><span><i className="legend-risk low" />Görece düşük sayı</span><span><i className="legend-risk moderate" />Orta-alt sayı</span><span><i className="legend-risk high" />Orta-üst sayı</span><span><i className="legend-risk critical" />Görece yüksek sayı</span><span><i className="legend-risk unavailable" />Senaryo verisi yok</span></div><p className="map-legend-note">Renkler, görüntülenen mahallelerdeki 2019 İBB–KRDAE ağır + çok ağır bina sayısı tahminlerini karşılaştırır; AFAD puanı veya bina/km² değildir.</p></div><button className="text-action" onClick={() => onNavigate('OSM Layers')}>KATMAN YÖNETİMİ <Icon name="arrow" size={13} /></button></div>
      </div>
      <aside className="detail-column">
        <div className="section-bar detail-section-bar"><div><span className="section-index">02</span><div><span className="section-kicker">ALAN PROFİLİ</span><h2>Mahalle ayrıntısı</h2></div></div>{selectedId && <span className="selected-indicator"><i />SEÇİLİ</span>}</div>
        <NeighborhoodDetails neighborhoodId={selectedId} />
        <GeographicInsights collection={collection} />
      </aside>
    </section>
    <ScenarioOverview totals={scenarioTotals} count={totals.scenarioCoverage} onNavigate={onNavigate} />
  </>
}

function MapToolsPanel({ visibility, onChange }: { visibility: MapLayerVisibility; onChange: (visibility: MapLayerVisibility) => void }) {
  const controls: Array<{ key: keyof MapLayerVisibility; label: string; color: string }> = [
    { key: 'neighborhoods', label: 'Mahalle sınırları', color: 'violet' },
    { key: 'buildings', label: 'OSM binaları', color: 'amber' },
    { key: 'hospitals', label: 'Hastaneler', color: 'red' },
    { key: 'fireStations', label: 'İtfaiye istasyonları', color: 'blue' },
    { key: 'roads', label: 'Yol ağı', color: 'gray' },
  ]
  return <aside className="map-tools-panel"><div className="tools-heading"><span>HARİTA KATMANLARI</span><small>KATMANLAR</small></div>{controls.map((control) => <label className="tool-toggle" key={control.key}><span className={`tool-swatch ${control.color}`} /><span>{control.label}</span><input type="checkbox" checked={visibility[control.key]} onChange={(event) => onChange({ ...visibility, [control.key]: event.target.checked })} /><i /></label>)}<div className="risk-control"><div><span>2019 HASAR TAHMİNİ</span><small>GÖRELİ SAYI</small></div><span className="risk-unavailable">AFAD skoru değildir.</span><div className="risk-scale"><i /><i /><i /><i /></div></div><div className="source-status"><span><Icon name="database" size={13} />VERİ KAYNAĞI</span><strong>Coğrafi veri kaynağı</strong><small>54 mahalle · 54 metrik · 54 senaryo</small></div></aside>
}

function MetricCard({ label, value, unit, detail, icon, accent }: { label: string; value: string; unit: string; detail: string; icon: string; accent: string }) {
  return <article className={`stat-card accent-${accent}`}><div className="stat-card-head"><span>{label}</span><i><Icon name={icon} size={16} /></i></div><div className="stat-reading"><strong>{value}</strong><span>{unit}</span></div><div className="stat-detail"><span className="stat-marker" />{detail}</div></article>
}

function GeographicInsights({ collection }: { collection: NeighborhoodFeatureCollection | null }) {
  const features = collection?.features ?? []
  const kadikoy = features.filter((feature) => feature.properties.district === 'Kadıköy').length
  const uskudar = features.filter((feature) => feature.properties.district === 'Üsküdar').length
  const hospitalCoverage = features.filter((feature) => feature.properties.metrics?.hospital_road_proxy_km !== null && feature.properties.metrics?.hospital_road_proxy_km !== undefined).length
  const fireCoverage = features.filter((feature) => feature.properties.metrics?.fire_station_road_proxy_km !== null && feature.properties.metrics?.fire_station_road_proxy_km !== undefined).length
  return <section className="intel-panel geographic-panel"><div className="panel-topline"><span><Icon name="database" size={14} /> COĞRAFİ KAPSAM</span><span className="panel-live"><i /> CANLI</span></div><div className="district-breakdown"><div><span>Kadıköy</span><strong>{kadikoy.toString().padStart(2, '0')} <small>mahalle</small></strong></div><div><span>Üsküdar</span><strong>{uskudar.toString().padStart(2, '0')} <small>mahalle</small></strong></div></div><div className="coverage-rows"><CoverageRow label="Hastane mesafesi proxy" count={hospitalCoverage} total={features.length} /><CoverageRow label="İtfaiye mesafesi proxy" count={fireCoverage} total={features.length} /></div><p className="fine-print">Yol mesafeleri yaklaşık OSM ağ proxy değerleridir; müdahale süresi değildir.</p></section>
}

function CoverageRow({ label, count, total }: { label: string; count: number; total: number }) {
  return <div className="coverage-row"><span>{label}</span><strong>{count} <small>/ {total}</small></strong></div>
}

interface ScenarioTotals {
  veryHeavyBuildings: number
  heavyBuildings: number
  moderateBuildings: number
  lightBuildings: number
  nightDeaths: number
  severeInjuries: number
  hospitalTreatment: number
  temporaryShelter: number
}

function getScenarioTotals(rows: Scenario2019[]): ScenarioTotals {
  return rows.reduce<ScenarioTotals>((totals, row) => ({
    veryHeavyBuildings: totals.veryHeavyBuildings + row.very_heavy_buildings,
    heavyBuildings: totals.heavyBuildings + row.heavy_buildings,
    moderateBuildings: totals.moderateBuildings + row.moderate_buildings,
    lightBuildings: totals.lightBuildings + row.light_buildings,
    nightDeaths: totals.nightDeaths + row.night_deaths,
    severeInjuries: totals.severeInjuries + row.severe_injuries,
    hospitalTreatment: totals.hospitalTreatment + row.hospital_treatment,
    temporaryShelter: totals.temporaryShelter + row.temporary_shelter,
  }), { veryHeavyBuildings: 0, heavyBuildings: 0, moderateBuildings: 0, lightBuildings: 0, nightDeaths: 0, severeInjuries: 0, hospitalTreatment: 0, temporaryShelter: 0 })
}

function ScenarioOverview({ totals, count, onNavigate }: { totals: ScenarioTotals; count: number; onNavigate: (page: Page) => void }) {
  const bands = [
    { label: 'Çok ağır hasar', value: totals.veryHeavyBuildings, tone: 'critical' },
    { label: 'Ağır hasar', value: totals.heavyBuildings, tone: 'high' },
    { label: 'Orta hasar', value: totals.moderateBuildings, tone: 'moderate' },
    { label: 'Hafif hasar', value: totals.lightBuildings, tone: 'low' },
  ]
  const max = Math.max(...bands.map((band) => band.value), 1)
  return <section className="bottom-grid">
    <article className="intel-panel scenario-distribution">
      <div className="bottom-panel-heading"><div><span className="section-kicker">TARİHSEL MODEL · 2019 İBB–KRDAE MW 7.5 GECE</span><h2>Senaryo hasar sınıfları</h2></div><button className="text-action" onClick={() => onNavigate('Scenario Analysis')}>SENARYO DETAYI <Icon name="arrow" size={13} /></button></div>
      {count > 0 ? <div className="scenario-bars">{bands.map((band) => <div className="scenario-row" key={band.label}><span>{band.label}</span><div className="scenario-track"><i className={`scenario-fill ${band.tone}`} style={{ width: `${Math.max((band.value / max) * 100, 1)}%` }} /></div><strong>{formatNumber(band.value)}</strong></div>)}</div> : <EmptyState text="Senaryo verisi bulunamadı." />}
      <p className="scenario-warning"><Icon name="info" size={13} /> Model tahminidir; gözlenmiş hasar, AFAD skoru veya güncel risk sınıflandırması değildir.</p>
    </article>
    <article className="intel-panel scenario-outcomes">
      <div className="bottom-panel-heading"><div><span className="section-kicker">MODEL ÇIKTILARI</span><h2>Toplam senaryo değerleri</h2></div><span className="scenario-count">{count} MAHALLE</span></div>
      {count > 0 ? <div className="outcome-grid"><Outcome label="Gece can kaybı" value={totals.nightDeaths} tone="critical" /><Outcome label="Ağır yaralı" value={totals.severeInjuries} tone="high" /><Outcome label="Hastanede tedavi" value={totals.hospitalTreatment} tone="moderate" /><Outcome label="Geçici barınma" value={totals.temporaryShelter} tone="low" /></div> : <EmptyState text="Senaryo değerleri yüklenemedi." />}
      <div className="source-line"><span>Kaynak</span><strong>İBB–KRDAE · 2019 gece senaryosu</strong></div>
    </article>
  </section>
}

function Outcome({ label, value, tone }: { label: string; value: number; tone: string }) {
  return <div className="outcome-cell"><span className={`outcome-dot ${tone}`} /><div><span>{label}</span><strong>{formatNumber(value)}</strong></div></div>
}

function RiskAnalysisPage({ features, loading, onSelect }: { features: NeighborhoodFeature[]; loading: boolean; onSelect: (feature: NeighborhoodFeature) => void }) {
  const withMetrics = features.filter((feature) => feature.properties.metrics).length
  return <>
    <section className="analysis-status-banner"><span className="status-symbol"><Icon name="info" size={18} /></span><div><strong>Resmî veya doğrulanmış bir deprem risk skoru mevcut değil.</strong><p>AFAD’ın resmî mahalle düzeyi sayısal değeri bu verilerde yok. Mahalle ayrıntısındaki canlı PGA_475 sorgusu tek noktayı gösterir; mahalle verisine veya skoruna dönüşmez. Aşağıdaki deneysel endeks, risk veya hasar olasılığı olarak yorumlanmamalıdır.</p></div><span className="status-tag">DENEYSEL</span></section>
    <div className="analysis-summary-grid"><MetricCard label="METRİK KAPSAMI" value={`${withMetrics}`} unit={`/ ${features.length} mahalle`} detail="Mahalle metrikleri mevcut" icon="database" accent="violet" /><MetricCard label="ERİŞİM GÖSTERGESİ" value={`${features.filter((feature) => feature.properties.metrics?.hospital_road_proxy_km != null || feature.properties.metrics?.fire_station_road_proxy_km != null).length}`} unit={`/ ${features.length} mahalle`} detail="Yol mesafesi proxy alanlarından biri mevcut" icon="map" accent="blue" /></div>
    <PriorityIndexPanel features={features} loading={loading} onSelect={onSelect} />
    <section className="intel-panel table-panel"><div className="bottom-panel-heading"><div><span className="section-kicker">MAHALLE ÖLÇEĞİNDE KAYNAK METRİKLER</span><h2>Gösterge envanteri</h2></div><span className="table-count">{features.length} KAYIT</span></div><div className="table-scroll"><table className="data-table"><thead><tr><th>MAHALLE</th><th>NÜFUS 2025</th><th>OSM BİNA</th><th>BİNA / KM²</th><th>HASTANE YOL PROXY</th><th>İTFAİYE YOL PROXY</th></tr></thead><tbody>{features.map((feature) => <RiskRow key={feature.properties.id} feature={feature} onSelect={() => onSelect(feature)} />)}</tbody></table>{loading && <EmptyState text="Mahalle verileri yükleniyor..." />}{!loading && !features.length && <EmptyState text="Gösterilecek mahalle metriği bulunamadı." />}</div></section>
  </>
}

function RiskRow({ feature, onSelect }: { feature: NeighborhoodFeature; onSelect: () => void }) {
  const properties = feature.properties
  const metrics = properties.metrics
  return <tr onClick={onSelect} tabIndex={0} onKeyDown={(event) => { if (event.key === 'Enter') onSelect() }}><td><button className="table-neighborhood" onClick={onSelect}><span>{properties.name}</span><small>{properties.district}</small></button></td><td>{formatNumber(properties.population_2025)}</td><td>{metrics ? formatNumber(metrics.osm_building_count_unique) : '—'}</td><td>{metrics ? formatDecimal(metrics.osm_buildings_per_km2) : '—'}</td><td>{metrics?.hospital_road_proxy_km == null ? '—' : `${formatDecimal(metrics.hospital_road_proxy_km)} km`}</td><td>{metrics?.fire_station_road_proxy_km == null ? '—' : `${formatDecimal(metrics.fire_station_road_proxy_km)} km`}</td></tr>
}

function ScenarioAnalysisPage({ collection, totals }: { collection: NeighborhoodFeatureCollection | null; totals: ScenarioTotals }) {
  const rows = collection?.features.flatMap((feature) => feature.properties.scenario_2019 ? [{ feature, scenario: feature.properties.scenario_2019 }] : []) ?? []
  return <><section className="analysis-status-banner scenario-banner"><span className="status-symbol"><Icon name="scenario" size={18} /></span><div><strong>2019 İBB–KRDAE Mw 7.5 gece senaryosu</strong><p>Kaynak senaryo alanıdır. Tarihsel model tahminleri; ölçülmüş güncel hasar veya AFAD risk skoru değildir.</p></div><span className="status-tag">{rows.length} MAHALLE</span></section><ScenarioOverview totals={totals} count={rows.length} onNavigate={() => undefined} /><section className="intel-panel table-panel"><div className="bottom-panel-heading"><div><span className="section-kicker">MAHALLE DETAYLARI</span><h2>Senaryo çıktıları</h2></div><span className="table-count">MODEL DEĞERLERİ</span></div><div className="table-scroll"><table className="data-table"><thead><tr><th>MAHALLE</th><th>ÇOK AĞIR BİNA</th><th>AĞIR BİNA</th><th>TOPLAM (AĞIR + ÇOK AĞIR)</th><th>GECE CAN KAYBI</th><th>AĞIR YARALI</th></tr></thead><tbody>{rows.map(({ feature, scenario }) => <tr key={feature.properties.id}><td><span className="table-neighborhood static"><span>{feature.properties.name}</span><small>{feature.properties.district}</small></span></td><td>{formatNumber(scenario.very_heavy_buildings)}</td><td>{formatNumber(scenario.heavy_buildings)}</td><td>{formatNumber(scenario.heavy_and_very_heavy_total)}</td><td>{formatNumber(scenario.night_deaths)}</td><td>{formatNumber(scenario.severe_injuries)}</td></tr>)}</tbody></table>{!rows.length && <EmptyState text="Senaryo verisi bulunamadı." />}</div></section></>
}

function NeighborhoodsPage({ features, loading, search, onSelect }: { features: NeighborhoodFeature[]; loading: boolean; search: string; onSelect: (feature: NeighborhoodFeature) => void }) {
  return <section className="intel-panel table-panel full-table-panel"><div className="bottom-panel-heading"><div><span className="section-kicker">KADIKÖY & ÜSKÜDAR</span><h2>Mahalle envanteri</h2></div><span className="table-count">{features.length} MAHALLE</span></div>{search && <p className="filter-note">“{search}” araması · sonuçlar güncel veri koleksiyonundan filtrelenir.</p>}<div className="table-scroll"><table className="data-table"><thead><tr><th>MAHALLE</th><th>İLÇE</th><th>2025 NÜFUS</th><th>ALAN</th><th>NÜFUS / KM²</th><th>METRİK</th><th>SENARYO</th></tr></thead><tbody>{features.map((feature) => <tr key={feature.properties.id} onClick={() => onSelect(feature)} tabIndex={0} onKeyDown={(event) => { if (event.key === 'Enter') onSelect(feature) }}><td><span className="table-neighborhood static"><span>{feature.properties.name}</span><small>{feature.properties.municipality_code}</small></span></td><td>{feature.properties.district}</td><td>{formatNumber(feature.properties.population_2025)}</td><td>{formatDecimal(feature.properties.area_km2)} km²</td><td>{formatNumber(feature.properties.population_per_km2)}</td><td>{feature.properties.metrics ? 'Mevcut' : 'Yok'}</td><td>{feature.properties.scenario_2019 ? '2019 model' : 'Yok'}</td></tr>)}</tbody></table>{loading && <EmptyState text="Mahalleler güncel veri kaynağından yükleniyor..." />}{!loading && !features.length && <EmptyState text="Aramayla eşleşen mahalle bulunamadı." />}</div></section>
}

function OSMLayersPage({ district, setDistrict, collection, loading, error, selectedId, onSelect, mapVisibility }: { district: DistrictFilter; setDistrict: (value: DistrictFilter) => void; collection: NeighborhoodFeatureCollection | null; loading: boolean; error: string | null; selectedId: string | null; onSelect: (id: string) => void; mapVisibility: MapLayerVisibility }) {
  return <section className="osm-page"><div className="osm-intro"><span className="section-index">04</span><div><span className="section-kicker">OPENSTREETMAP · ODbL 1.0</span><h2>Coğrafi veri katmanları</h2><p>Bina, sağlık tesisi ve yol geometrileri haritanın mevcut görünüm sınırlarına göre güncel veri kaynağından alınır.</p></div><label className="location-select"><Icon name="pin" size={14} /><select aria-label="Katman ilçe filtresi" value={district} onChange={(event) => setDistrict(event.target.value as DistrictFilter)}><option>İki ilçe</option><option>Kadıköy</option><option>Üsküdar</option></select><Icon name="chevron" size={12} /></label></div><div className="osm-map-layout"><div className="map-frame osm-map-frame"><RiskMap district={district} neighborhoods={collection} neighborhoodsLoading={loading} neighborhoodsError={error} selectedNeighborhoodId={selectedId} onNeighborhoodSelect={onSelect} visibleLayers={mapVisibility} /></div><NeighborhoodDetails neighborhoodId={selectedId} /></div><p className="osm-footnote">OSM kapsamı değişebilir. Bina ayak izleri yapısal güvenlik bilgisi içermez; yol geometrileri trafik, kapanma veya müdahale süresi verisi değildir.</p></section>
}

function ReportsPage({ collection }: { collection: NeighborhoodFeatureCollection | null }) {
  const features = collection?.features ?? []
  const scenarioRows = features.flatMap((feature) => feature.properties.scenario_2019 ? [{ feature, scenario: feature.properties.scenario_2019 }] : [])
  const rankedScenario = [...scenarioRows].sort((left, right) => right.scenario.heavy_and_very_heavy_total - left.scenario.heavy_and_very_heavy_total).slice(0, 8)
  const rankedBuildings = [...features].filter((feature) => feature.properties.metrics).sort((left, right) => (right.properties.metrics?.osm_building_count_unique ?? 0) - (left.properties.metrics?.osm_building_count_unique ?? 0)).slice(0, 8)
  const population = sum(features, (feature) => feature.properties.population_2025)
  const buildingCount = sum(features, (feature) => feature.properties.metrics?.osm_building_count_unique ?? 0)
  const hospitalCoverage = features.filter((feature) => feature.properties.metrics?.hospital_road_proxy_km != null).length
  const fireCoverage = features.filter((feature) => feature.properties.metrics?.fire_station_road_proxy_km != null).length

  if (!features.length) {
    return <section className="intel-panel report-empty"><span className="report-empty-icon"><Icon name="report" size={22} /></span><span className="section-kicker">ANALİZ RAPORU</span><h2>Rapor verisi henüz yüklenmedi</h2><p>Veri bağlantısı sağlandığında mahalle, bina, erişim ve senaryo çıktıları bu sayfada gösterilir.</p></section>
  }

  const scenarioThresholds = getReportScenarioThresholds(scenarioRows.map((row) => row.scenario.heavy_and_very_heavy_total))
  const distribution = getReportDistribution(scenarioRows, scenarioThresholds)

  return (
    <div className="report-page">
      <section className="report-toolbar"><div><span className="section-kicker">ANALİZ RAPORU</span><h2>Kadıköy ve Üsküdar mahalle değerlendirmesi</h2></div><button type="button" className="pdf-button" onClick={() => window.print()}><Icon name="report" size={16} />PDF olarak oluştur</button></section>
      <div className="report-print-area">
        <section className="report-meta"><div><span>ÇALIŞMA ALANI</span><strong>Kadıköy · Üsküdar</strong></div><div><span>MAHALLE KAPSAMI</span><strong>{features.length} mahalle</strong></div><div><span>SENARYO</span><strong>İBB–KRDAE 2019 · Mw 7.5</strong></div></section>
        <section className="report-summary-grid"><ReportStat label="Toplam nüfus" value={formatNumber(population)} /><ReportStat label="OSM bina sayısı" value={formatNumber(buildingCount)} /><ReportStat label="Hastane erişimi verisi" value={`${hospitalCoverage} / ${features.length}`} /><ReportStat label="İtfaiye erişimi verisi" value={`${fireCoverage} / ${features.length}`} /></section>
        <PriorityIndexReport />
        <section className="report-grid">
          <article className="intel-panel report-panel"><div className="bottom-panel-heading"><div><span className="section-kicker">SENARYO SAYI DAĞILIMI</span><h2>Ağır + çok ağır bina tahminleri</h2></div></div><div className="report-distribution">{distribution.map((band) => <div className="report-band-row" key={band.label}><span><i className={`report-band-dot ${band.tone}`} />{band.label}</span><div className="report-band-track"><i className={`scenario-fill ${band.tone}`} style={{ width: `${band.count ? Math.max((band.count / features.length) * 100, 3) : 0}%` }} /></div><strong>{band.count} mahalle</strong></div>)}</div><p className="report-note">Gruplar, görüntülenen mahallelerdeki 2019 senaryo ağır + çok ağır bina sayısı tahminlerini göreli olarak karşılaştırır. Bu değerler yoğunluk, AFAD puanı veya güncel risk sınıfı değildir.</p></article>
          <article className="intel-panel report-panel"><div className="bottom-panel-heading"><div><span className="section-kicker">SENARYO SIRALAMASI</span><h2>En yüksek model yoğunluğu</h2></div></div><div className="report-ranking">{rankedScenario.map(({ feature, scenario }, index) => <div key={feature.properties.id}><span>{String(index + 1).padStart(2, '0')}</span><strong>{feature.properties.name}</strong><small>{scenario.heavy_and_very_heavy_total} ağır + çok ağır bina</small></div>)}</div></article>
        </section>
        <section className="report-grid report-bottom-grid"><article className="intel-panel report-panel"><div className="bottom-panel-heading"><div><span className="section-kicker">BİNA ENVANTERİ</span><h2>En yüksek mahalle bina sayıları</h2></div></div><div className="report-ranking building-ranking">{rankedBuildings.map((feature, index) => <div key={feature.properties.id}><span>{String(index + 1).padStart(2, '0')}</span><strong>{feature.properties.name}</strong><small>{formatNumber(feature.properties.metrics?.osm_building_count_unique ?? 0)} OSM bina izi</small></div>)}</div></article><article className="intel-panel report-panel report-sources"><div className="bottom-panel-heading"><div><span className="section-kicker">VERİ VE YÖRÜNGE</span><h2>Rapor kapsamı</h2></div></div><ul><li>Mahalle sınırları ve nüfus değerleri güncel veri koleksiyonundan alınır.</li><li>Bina ve yol verileri OpenStreetMap ODbL kaynaklı katmanlardan sağlanır.</li><li>Hastane ve itfaiye mesafeleri yol ağı proxy değeridir; müdahale süresi değildir.</li><li>2019 senaryo değerleri tarihsel model tahminidir; güncel resmi hasar veya risk sonucunu göstermeyecektir.</li></ul></article></section>
      </div>
    </div>
  )
}

function ReportStat({ label, value }: { label: string; value: string }) {
  return <article className="report-stat"><span>{label}</span><strong>{value}</strong></article>
}

function getReportScenarioThresholds(values: number[]): [number, number, number] {
  const sorted = [...values].sort((left, right) => left - right)
  if (!sorted.length) return [0, 0, 0]
  const quartile = (index: number) => sorted[Math.min(sorted.length - 1, Math.max(0, Math.floor((sorted.length - 1) * index)))]
  return [quartile(0.25), quartile(0.5), quartile(0.75)]
}

function getReportDistribution(rows: Array<{ scenario: Scenario2019 }>, thresholds: [number, number, number]) {
  const bands = [
    { label: 'Görece düşük sayı', tone: 'low', count: 0 },
    { label: 'Orta-alt sayı', tone: 'moderate', count: 0 },
    { label: 'Orta-üst sayı', tone: 'high', count: 0 },
    { label: 'Görece yüksek sayı', tone: 'critical', count: 0 },
  ]
  rows.forEach(({ scenario }) => {
    const value = scenario.heavy_and_very_heavy_total
    const index = value > thresholds[2] ? 3 : value > thresholds[1] ? 2 : value >= thresholds[0] ? 1 : 0
    bands[index].count += 1
  })
  return bands
}

function EmptyState({ text }: { text: string }) {
  return <div className="inline-empty"><span className="loading-pulse" />{text}</div>
}

function sum<T>(items: T[], getValue: (item: T) => number): number {
  return items.reduce((total, item) => total + getValue(item), 0)
}

function formatNumber(value: number): string {
  return value.toLocaleString('tr-TR')
}

function formatDecimal(value: number): string {
  return value.toLocaleString('tr-TR', { maximumFractionDigits: 1 })
}

function getPageTitle(page: Page): string {
  switch (page) {
    case 'Interactive Map': return 'Etkileşimli harita'
    case 'Risk Analysis': return 'Risk analizi'
    case 'Scenario Analysis': return 'Senaryo analizi'
    case 'Neighborhoods': return 'Mahalleler'
    case 'OSM Layers': return 'OSM katmanları'
    case 'Reports': return 'Raporlar'
  }
}

function getPageDescription(page: Page): string {
  switch (page) {
    case 'Interactive Map': return 'Gerçek mahalle sınırlarını ve kaynaklı coğrafi katmanları birlikte inceleyin.'
    case 'Risk Analysis': return 'Mevcut mahalle metriklerini kaynaklarıyla inceleyin.'
    case 'Scenario Analysis': return 'Tarihsel İBB–KRDAE model çıktılarını güncel risk göstergelerinden ayrı değerlendirin.'
    case 'Neighborhoods': return 'Kadıköy ve Üsküdar mahallelerinin güncel temel envanteri.'
    case 'OSM Layers': return 'OpenStreetMap bina, tesis ve yol verilerinin görünüm alanı bazlı katmanları.'
    case 'Reports': return 'Gerçek mahalle, bina ve senaryo verileriyle raporlama.'
  }
}

export default App
