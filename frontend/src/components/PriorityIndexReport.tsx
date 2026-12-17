import { useApiResource } from '../hooks/useApiResource'
import { priorityIndexPath } from '../services/api'
import type { PriorityIndexResponse, PriorityIndexResult } from '../types'

const profileColumns = [
  { key: 'scenario_emphasis', label: 'Senaryo' },
  { key: 'exposure_emphasis', label: 'Maruziyet' },
  { key: 'access_emphasis', label: 'Erişim' },
] as const

const missingInputLabels: Record<string, string> = {
  scenario_impact: '2019 senaryo çıktısı eksik',
  exposure: 'nüfus veya OSM bina yoğunluğu eksik',
  access_gap: 'hastane/itfaiye yol mesafesi eksik',
}

export default function PriorityIndexReport() {
  const index = useApiResource<PriorityIndexResponse>(priorityIndexPath)

  if (index.status === 'loading') {
    return <section className="intel-panel priority-report-panel" role="status">Endeks rapor verisi yükleniyor...</section>
  }
  if (index.status === 'error') {
    return <section className="intel-panel priority-report-panel priority-index-error" role="alert">
      <strong>Endeks raporu yüklenemedi</strong>
      <p>{index.error}</p>
    </section>
  }
  if (!index.data) return null

  const data = index.data
  const rankedResults = data.results
    .filter((result) => result.rank_by_profile.balanced !== null)
    .sort((left, right) => (left.rank_by_profile.balanced ?? Infinity) - (right.rank_by_profile.balanced ?? Infinity))
    .slice(0, 10)
  const unscored = data.results.filter((result) => result.rank_by_profile.balanced === null)

  return <section className="intel-panel report-panel priority-report-panel">
    <div className="bottom-panel-heading">
      <div><span className="section-kicker">GÖRECELİ ÖNCELİK · AĞIRLIK DUYARLILIĞI</span><h2>Öncelik endeksi: ilk 10 mahalle</h2></div>
      <span className="table-count">{data.scored_count} / {data.total_count} PUANLANDI</span>
    </div>
    <p className="report-note">{data.disclaimer}</p>
    <p className="priority-report-method">
      Dengeli endeks puanı 0–100 ölçeğindedir. Her sıralama yalnızca üç boyutu da bulunan mahalleleri kapsar.
      Bileşen sütunları min-max normalize edilmiş 0–1 değerleri gösterir. Sıralamalar Kadıköy ve Üsküdar'ın
      tamamındaki 53 puanlanmış mahalleye göre hesaplanır; aralık dört profil içindeki en iyi ve en düşük sıradır.
    </p>
    <div className="table-scroll">
      <table className="data-table priority-report-table">
        <thead><tr><th>DENGELİ SIRA</th><th>MAHALLE</th><th>PUAN / 100</th><th>SENARYO BİLEŞENİ / 1</th><th>MARUZİYET BİLEŞENİ / 1</th><th>ERİŞİM BİLEŞENİ / 1</th>{profileColumns.map((column) => <th key={column.key}>{column.label} SIRASI</th>)}<th>SIRA ARALIĞI</th></tr></thead>
        <tbody>{rankedResults.map((result) => <PriorityReportRow key={result.neighborhood_id} result={result} />)}</tbody>
      </table>
    </div>
    <p className="priority-report-method">{data.normalization_note}</p>
    <p className="priority-report-method">{data.data_vintage_note}</p>
    {unscored.length > 0 && <p className="priority-report-missing">
      Puanlanmayan mahalleler ve nedenleri: {unscored.map((result) => `${result.name} (${formatMissingInputs(result)})`).join(', ')}.
      Eksik girdiler endeks içinde doldurulmamıştır.
    </p>}
  </section>
}

function PriorityReportRow({ result }: { result: PriorityIndexResult }) {
  return <tr>
    <td>{result.rank_by_profile.balanced ?? '—'}</td>
    <td><span className="table-neighborhood static"><span>{result.name}</span><small>{result.district}</small></span></td>
    <td>{formatScore(result.score_by_profile.balanced)}</td>
    <td>{formatComponent(result.components.scenario_impact)}</td>
    <td>{formatComponent(result.components.exposure)}</td>
    <td>{formatComponent(result.components.access_gap)}</td>
    {profileColumns.map((column) => <td key={column.key}>{formatRank(result, column.key)}</td>)}
    <td>{result.rank_min === null ? '—' : `#${result.rank_min}–#${result.rank_max}`}</td>
  </tr>
}

function formatMissingInputs(result: PriorityIndexResult): string {
  return result.missing_inputs.map((input) => missingInputLabels[input] ?? input).join('; ') || 'girdi yetersiz'
}

function formatScore(score: number | null): string {
  return score === null ? 'Puanlanmadı' : score.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatComponent(value: number | null): string {
  return value === null ? '—' : value.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatRank(result: PriorityIndexResult, key: string): string {
  const rank = result.rank_by_profile[key]
  return rank === null || rank === undefined ? '—' : `#${rank}`
}
