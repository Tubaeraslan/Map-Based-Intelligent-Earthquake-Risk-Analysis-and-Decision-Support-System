import { useState } from 'react'
import { useApiResource } from '../hooks/useApiResource'
import { priorityIndexPath } from '../services/api'
import type { NeighborhoodFeature, PriorityIndexResponse, PriorityIndexResult } from '../types'

interface Props {
  features: NeighborhoodFeature[]
  loading: boolean
  onSelect: (feature: NeighborhoodFeature) => void
}

const missingInputLabels: Record<string, string> = {
  scenario_impact: '2019 senaryo çıktısı eksik',
  exposure: 'nüfus veya OSM bina yoğunluğu eksik',
  access_gap: 'hastane/itfaiye yol mesafesi eksik',
}

export default function PriorityIndexPanel({ features, loading, onSelect }: Props) {
  const index = useApiResource<PriorityIndexResponse>(priorityIndexPath)
  const [selectedProfile, setSelectedProfile] = useState('balanced')

  if (index.status === 'loading') {
    return <section className="intel-panel priority-index-panel" role="status">Göreceli öncelik endeksi yükleniyor...</section>
  }
  if (index.status === 'error') {
    return <section className="intel-panel priority-index-panel priority-index-error" role="alert">
      <strong>Öncelik endeksi yüklenemedi</strong>
      <p>{index.error}</p>
    </section>
  }
  if (!index.data) return null

  const data = index.data
  const profile = data.profiles.find((item) => item.key === selectedProfile) ?? data.profiles[0]
  if (!profile) {
    return <section className="intel-panel priority-index-panel priority-index-error" role="alert">
      <strong>Öncelik endeksi yöntem profili bulunamadı</strong>
    </section>
  }

  const resultsById = new Map(data.results.map((result) => [result.neighborhood_id, result]))
  const rows = [...features].sort((left, right) => {
    const leftScore = resultsById.get(left.properties.id)?.score_by_profile[profile.key] ?? null
    const rightScore = resultsById.get(right.properties.id)?.score_by_profile[profile.key] ?? null
    if (leftScore === null) return rightScore === null ? left.properties.name.localeCompare(right.properties.name, 'tr') : 1
    if (rightScore === null) return -1
    return rightScore - leftScore
  })

  return <section className="intel-panel priority-index-panel">
    <div className="priority-index-heading">
      <div>
        <span className="section-kicker">DENEYSEL · KAYNAK GÖSTERGELERİ</span>
        <h2>Göreceli mahalle öncelik endeksi</h2>
      </div>
      <label className="priority-profile-select">
        <span>Ağırlık senaryosu</span>
        <select aria-label="Ağırlık senaryosu" value={profile.key} onChange={(event) => setSelectedProfile(event.target.value)}>
          {data.profiles.map((item) => <option key={item.key} value={item.key}>{item.label}</option>)}
        </select>
      </label>
    </div>
    <p className="priority-index-disclaimer">{data.disclaimer}</p>
    <div className="priority-dimensions" aria-label="Endeks bileşenleri">
      <div><strong>2019 senaryo etkisi · {formatPercent(profile.weights.scenario_impact)}</strong><span>Ağır + çok ağır bina model tahmini</span></div>
      <div><strong>Maruziyet · {formatPercent(profile.weights.exposure)}</strong><span>Nüfus ve OSM bina yoğunluğu ortalaması</span></div>
      <div><strong>Erişim açığı · {formatPercent(profile.weights.access_gap)}</strong><span>Hastane ve itfaiye yol mesafesi proxy ortalaması</span></div>
    </div>
    <p className="priority-profile-rationale">{profile.rationale} Ağırlık duyarlılığı, alternatif profillerdeki sıra aralığıyla gösterilir.</p>
    <div className="priority-index-meta">
      <span>Puanlanan: <strong>{data.scored_count} / {data.total_count}</strong></span>
      <span>Eksik girdi nedeniyle puansız: <strong>{data.unscored_count}</strong></span>
      <span>{data.normalization_note}</span>
    </div>
    <p className="priority-vintage-note">{data.data_vintage_note}</p>

    <div className="table-scroll">
      <table className="data-table priority-index-table">
        <thead><tr><th>SEÇİLİ SIRA</th><th>MAHALLE</th><th>PUAN / 100</th><th>SENARYO BİLEŞENİ / 1</th><th>MARUZİYET BİLEŞENİ / 1</th><th>ERİŞİM BİLEŞENİ / 1</th><th>DENGELİ</th><th>SENARYO AĞIRLIKLI</th><th>MARUZİYET AĞIRLIKLI</th><th>ERİŞİM AĞIRLIKLI</th><th>SIRA ARALIĞI</th></tr></thead>
        <tbody>
          {rows.map((feature) => {
            const result = resultsById.get(feature.properties.id)
            return <PriorityIndexRow
              key={feature.properties.id}
              feature={feature}
              result={result}
              profileKey={profile.key}
              onSelect={() => onSelect(feature)}
            />
          })}
        </tbody>
      </table>
      {loading && <div className="inline-empty"><span className="loading-pulse" />Mahalle verileri yükleniyor...</div>}
      {!loading && !rows.length && <div className="inline-empty">Gösterilecek mahalle bulunamadı.</div>}
    </div>
  </section>
}

function PriorityIndexRow({ feature, result, profileKey, onSelect }: {
  feature: NeighborhoodFeature
  result: PriorityIndexResult | undefined
  profileKey: string
  onSelect: () => void
}) {
  const score = result?.score_by_profile[profileKey] ?? null
  const rank = result?.rank_by_profile[profileKey] ?? null
  const missing = result?.missing_inputs.map((input) => missingInputLabels[input] ?? input).join('; ')
  const unavailableReason = missing || (result ? 'Eksik veya geçersiz girdi' : 'Endeks kaydı bulunamadı')

  return <tr>
    <td>{rank === null ? '—' : rank}</td>
    <td><button className="table-neighborhood" onClick={onSelect}><span>{feature.properties.name}</span><small>{feature.properties.district}</small></button></td>
    <td>{score === null ? <><span className="priority-unscored">Puanlanmadı</span><small className="priority-unscored-reason">{unavailableReason}</small></> : formatDecimal(score)}</td>
    <td>{formatComponent(result?.components.scenario_impact ?? null)}</td>
    <td>{formatComponent(result?.components.exposure ?? null)}</td>
    <td>{formatComponent(result?.components.access_gap ?? null)}</td>
    <td>{formatRank(result, 'balanced')}</td>
    <td>{formatRank(result, 'scenario_emphasis')}</td>
    <td>{formatRank(result, 'exposure_emphasis')}</td>
    <td>{formatRank(result, 'access_emphasis')}</td>
    <td>{result?.rank_min === null || result?.rank_min === undefined ? '—' : `#${result.rank_min}–#${result.rank_max}`}</td>
  </tr>
}

function formatRank(result: PriorityIndexResult | undefined, profileKey: string): string {
  const rank = result?.rank_by_profile[profileKey] ?? null
  return rank === null ? '—' : `#${rank}`
}

function formatPercent(value: number): string {
  return `${(value * 100).toLocaleString('tr-TR', { maximumFractionDigits: 1 })}%`
}

function formatComponent(value: number | null): string {
  return value === null ? '—' : value.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatDecimal(value: number): string {
  return value.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}
