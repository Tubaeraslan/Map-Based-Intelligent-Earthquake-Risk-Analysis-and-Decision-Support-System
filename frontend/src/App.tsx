import { useState } from 'react'
import RiskMap from './components/RiskMap'
import type { District, Page, PointSelection } from './types'
import './App.css'

const navigation: { id: Page; label: string; icon: string }[] = [
  { id: 'Dashboard', label: 'Genel bakış', icon: 'grid' },
  { id: 'Risk Map', label: 'Risk haritası', icon: 'map' },
  { id: 'Analysis', label: 'Analiz', icon: 'chart' },
  { id: 'Reports', label: 'Raporlar', icon: 'file' },
  { id: 'About', label: 'Proje hakkında', icon: 'info' },
]

function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const paths: Record<string, React.ReactNode> = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
    map: <><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3z" /><path d="M9 3v15m6-12v15" /></>,
    chart: <><path d="M3 3v18h18" /><path d="m19 9-5 5-4-4-5 5" /></>,
    file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6M8 13h8m-8 4h8" /></>,
    info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v5m0-8h.01" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
    pin: <><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" /><circle cx="12" cy="10" r="2" /></>,
    layers: <><path d="m12 3 9 5-9 5-9-5 9-5Z" /><path d="m3 12 9 5 9-5m-18 5 9 5 9-5" /></>,
    arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
    chevron: <path d="m9 18 6-6-6-6" />,
    close: <><path d="m18 6-12 12M6 6l12 12" /></>,
    pulse: <><path d="M3 12h4l3-8 4 16 3-8h4" /></>,
    compass: <><circle cx="12" cy="12" r="9" /><path d="m15.5 8.5-2 5-5 2 2-5 5-2Z" /></>,
  }
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>
}

function App() {
  const [page, setPage] = useState<Page>('Dashboard')
  const [district, setDistrict] = useState<District>('İki ilçe')
  const [selectedPoint, setSelectedPoint] = useState<PointSelection | null>(null)
  const pageTitle = page === 'Dashboard' ? 'Genel bakış' : page === 'Risk Map' ? 'Risk haritası' : page === 'Analysis' ? 'Analiz' : page === 'Reports' ? 'Raporlar' : 'Proje hakkında'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#dashboard" onClick={() => setPage('Dashboard')} aria-label="Deprem Atlası ana sayfa">
          <span className="brand-mark"><Icon name="pulse" size={21} /></span>
          <span className="brand-copy"><strong>Deprem Atlası</strong><small>KARAR DESTEK PLATFORMU</small></span>
        </a>
        <div className="sidebar-section-label">ÇALIŞMA ALANI</div>
        <nav className="main-nav" aria-label="Ana gezinme">
          {navigation.map((item) => (
            <button key={item.id} aria-label={item.label} className={`nav-item ${page === item.id ? 'active' : ''}`} onClick={() => setPage(item.id)}>
              <Icon name={item.icon} size={18} /><span>{item.label}</span>{page === item.id && <span className="nav-active-dot" />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="scope-card">
            <span className="scope-icon"><Icon name="pin" size={16} /></span>
            <div><strong>Çalışma alanı</strong><span>Kadıköy · Üsküdar</span></div>
            <span className="scope-status" aria-label="Veri bekleniyor" />
          </div>
          <div className="sidebar-foot"><span className="status-indicator" />Veri bağlantısı bekleniyor</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>ÇALIŞMA ALANI</span><Icon name="chevron" size={13} /><strong>{pageTitle}</strong></div>
          <div className="topbar-right"><span className="project-tag"><span className="status-indicator" />Veri hazırlık aşaması</span></div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow">İSTANBUL · KADIKÖY & ÜSKÜDAR</div><h1>{pageTitle}</h1><p>{page === 'Dashboard' ? 'İlçe ve mahalle ölçeğinde deprem tehlikesi ile erişilebilirliği birlikte değerlendirin.' : page === 'Risk Map' ? 'Çalışma alanını harita üzerinde inceleyin ve bir konum seçin.' : page === 'Analysis' ? 'Mahalle karşılaştırması için planlanan göstergeler ve analiz çerçevesi.' : page === 'Reports' ? 'Oluşturulmuş analiz raporları.' : 'Projenin kapsamı, yaklaşımı ve sınırları.'}</p></div>
            <div className="as-of"><span className="as-of-icon"><Icon name="compass" size={16} /></span><span><small>ÇALIŞMA ALANI</small><strong>İstanbul, Türkiye</strong></span></div>
          </div>

          {page === 'Dashboard' && <Dashboard district={district} setDistrict={setDistrict} selectedPoint={selectedPoint} setSelectedPoint={setSelectedPoint} setPage={setPage} />}
          {page === 'Risk Map' && <MapPage district={district} setDistrict={setDistrict} selectedPoint={selectedPoint} setSelectedPoint={setSelectedPoint} />}
          {page === 'Analysis' && <AnalysisPage />}
          {page === 'Reports' && <ReportsPage />}
          {page === 'About' && <AboutPage />}
          <footer className="page-footer"><span>Deprem Atlası <span className="footer-separator">/</span> Akademik karar destek çalışması</span><span>Veri ve yöntem doğrulandıkça güncellenecektir</span></footer>
        </div>
      </main>
    </div>
  )
}

function DistrictSelect({ district, onChange }: { district: District; onChange: (value: District) => void }) {
  return <label className="district-select"><Icon name="pin" size={15} /><select aria-label="İlçe seç" value={district} onChange={(event) => onChange(event.target.value as District)}><option>İki ilçe</option><option>Kadıköy</option><option>Üsküdar</option></select><span className="select-chevron"><Icon name="chevron" size={13} /></span></label>
}

function Dashboard({ district, setDistrict, selectedPoint, setSelectedPoint, setPage }: { district: District; setDistrict: (value: District) => void; selectedPoint: PointSelection | null; setSelectedPoint: (value: PointSelection) => void; setPage: (value: Page) => void }) {
  const indicators = [
    { label: 'Mahalle verisi', value: 'Bekleniyor', note: 'Sınırlar ve nitelikler', icon: 'map' },
    { label: 'Deprem tehlikesi', value: 'Hesaplanmadı', note: 'Kaynak veri bekleniyor', icon: 'pulse' },
    { label: 'Erişilebilirlik', value: 'Hesaplanmadı', note: 'Hastane · itfaiye', icon: 'compass' },
    { label: 'Öncelik endeksi', value: 'Hazır değil', note: 'Göreceli karşılaştırma', icon: 'chart' },
  ]
  return <>
    <section className="indicator-grid" aria-label="Özet göstergeler">{indicators.map((item) => <article className="indicator-card" key={item.label}><div className="indicator-top"><span>{item.label}</span><span className="indicator-icon"><Icon name={item.icon} size={17} /></span></div><strong className="indicator-value">{item.value}</strong><span className="indicator-note"><span className="tiny-dot" />{item.note}</span></article>)}</section>
    <div className="dashboard-grid">
      <section className="panel map-panel">
        <div className="panel-heading"><div><div className="panel-kicker">COĞRAFİ GÖRÜNÜM</div><h2>Çalışma alanı</h2></div><DistrictSelect district={district} onChange={setDistrict} /></div>
        <RiskMap district={district} selectedPoint={selectedPoint} onPointSelect={setSelectedPoint} />
        <div className="map-caption"><span><Icon name="layers" size={14} /> Temel harita</span><span><span className="layer-unavailable" />Analiz katmanı mevcut değil</span><button onClick={() => setPage('Risk Map')}>Haritayı aç <Icon name="arrow" size={14} /></button></div>
      </section>
      <div className="side-panels">
        <section className="panel distribution-panel"><div className="panel-heading"><div><div className="panel-kicker">GÖSTERGE DAĞILIMI</div><h2>Risk görünümü</h2></div><span className="quiet-badge">Veri bekleniyor</span></div><div className="empty-chart"><div className="empty-chart-icon"><Icon name="chart" size={21} /></div><strong>Henüz analiz sonucu yok</strong><p>Mahalle verileri bağlandığında risk göstergeleri burada görüntülenecek.</p></div><div className="distribution-legend"><span><i className="legend-dot low" />Düşük</span><span><i className="legend-dot mid" />Orta</span><span><i className="legend-dot high" />Yüksek</span></div></section>
        <section className="panel analysis-preview"><div className="panel-heading"><div><div className="panel-kicker">ANALİZ ÇERÇEVESİ</div><h2>Değerlendirme başlıkları</h2></div><button className="icon-button" aria-label="Analiz bölümüne git" onClick={() => setPage('Analysis')}><Icon name="arrow" size={16} /></button></div><div className="analysis-list"><span><i className="analysis-bullet seismic" />Deprem tehlikesi</span><span><i className="analysis-bullet density" />Bina ve nüfus yoğunluğu</span><span><i className="analysis-bullet access" />Kritik noktalara erişim</span></div></section>
      </div>
    </div>
    <section className="notice-strip"><span className="notice-icon"><Icon name="info" size={17} /></span><p><strong>Yorumlama notu</strong> Bu çalışma mahalleler arasında göreceli bir alan öncelik endeksi hedefler; bina bazında hasar veya yıkım tahmini değildir.</p><button className="notice-link" onClick={() => setPage('About')}>Kapsamı incele <Icon name="chevron" size={14} /></button></section>
  </>
}

function MapPage({ district, setDistrict, selectedPoint, setSelectedPoint }: { district: District; setDistrict: (value: District) => void; selectedPoint: PointSelection | null; setSelectedPoint: (value: PointSelection) => void }) {
  return <section className="panel full-map-panel"><div className="panel-heading"><div><div className="panel-kicker">ETKİLEŞİMLİ HARİTA</div><h2>Kadıköy ve Üsküdar</h2><p className="panel-subtitle">Yakınlaştırın, haritada gezinin veya koordinat seçin.</p></div><DistrictSelect district={district} onChange={setDistrict} /></div><RiskMap district={district} selectedPoint={selectedPoint} onPointSelect={setSelectedPoint} /><div className="map-page-legend"><span><i className="legend-swatch basemap" />Temel harita</span><span><i className="legend-swatch no-data" />Mahalle ve analiz katmanları henüz yok</span><span className="map-attribution-note">Harita verisi: © OpenStreetMap contributors</span></div></section>
}

function AnalysisPage() {
  const metrics = [
    { number: '01', title: 'Deprem tehlikesi', description: 'Kullanılabilir ve belgelenmiş deprem tehlikesi verileriyle mahalle ölçeğinde değerlendirme.', source: 'Veri kaynağı belirlenecek' },
    { number: '02', title: 'Bina ve nüfus yoğunluğu', description: 'Mahallelerin maruziyetini anlamaya yardımcı olacak yoğunluk göstergeleri.', source: 'Veri kaynağı belirlenecek' },
    { number: '03', title: 'Kritik noktalara erişim', description: 'Hastane ve itfaiye gibi hizmetlere erişilebilirliğin incelenmesi.', source: 'Veri kaynağı belirlenecek' },
  ]
  return <><section className="panel analysis-intro"><span className="analysis-intro-icon"><Icon name="pulse" size={20} /></span><div><div className="panel-kicker">YÖNTEM DURUMU</div><h2>Göstergeler tanımlı, analiz verisi bekleniyor</h2><p>Güvenilir kaynaklar ve hesaplama yöntemi doğrulanmadan puan veya sıralama üretilmez.</p></div><span className="quiet-badge">Hazırlık aşaması</span></section><div className="metric-grid">{metrics.map((metric) => <article className="panel metric-card" key={metric.number}><span className="metric-number">{metric.number}</span><h2>{metric.title}</h2><p>{metric.description}</p><div className="metric-source"><span className="status-indicator" />{metric.source}</div></article>)}</div><section className="method-note"><Icon name="info" size={17} /><p><strong>Endeks sınırı:</strong> Hedeflenen çıktı, mahalleler arasında göreceli alan önceliği karşılaştırmasıdır. Bina güvenliği veya resmî mühendislik değerlendirmesi yerine geçmez.</p></section></>
}

function ReportsPage() {
  return <section className="panel empty-page"><div className="empty-page-icon"><Icon name="file" size={24} /></div><div className="panel-kicker">RAPOR ARŞİVİ</div><h2>Henüz rapor oluşturulmadı</h2><p>Analiz verileri ve yöntem doğrulandığında raporlar burada listelenecek.</p><span className="quiet-badge">Rapor bulunamadı</span></section>
}

function AboutPage() {
  return <div className="about-layout"><section className="panel about-main"><div className="panel-kicker">PROJE ÖZETİ</div><h2>Mahalle ölçeğinde, veriye dayalı karar desteği</h2><p>Deprem Atlası; Kadıköy ve Üsküdar mahallelerini deprem tehlikesi, bina ve nüfus yoğunluğu ile kritik hizmetlere erişilebilirlik gibi ölçütlerle karşılaştırmayı amaçlayan harita tabanlı bir akademik çalışmadır.</p><div className="about-boundary"><Icon name="info" size={18} /><p>Üretilecek puan mahalleler arasında <strong>göreceli alan öncelik endeksidir.</strong> Binaların depremde yıkılıp yıkılmayacağını tahmin etmez ve resmî mühendislik risk raporu değildir.</p></div></section><section className="panel about-status"><div className="panel-kicker">MEVCUT DURUM</div><h2>Veri entegrasyonu bekleniyor</h2><div className="status-row"><span className="status-indicator" /><span>Backend API uç noktası henüz tanımlı değil</span></div><div className="status-row"><span className="status-indicator" /><span>Analiz verisi ve mahalle sınırları mevcut değil</span></div><div className="status-row"><span className="status-indicator ready" /><span>Harita altlığı etkileşime açık</span></div></section></div>
}

export default App
