import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { NeighborhoodFeature, NeighborhoodFeatureCollection, PriorityIndexResponse } from './types'
import App from './App'

vi.mock('./components/RiskMap', () => ({
  default: ({
    neighborhoods,
    onNeighborhoodSelect,
  }: {
    neighborhoods: NeighborhoodFeatureCollection | null
    onNeighborhoodSelect: (id: string) => void
  }) => (
    <div aria-label="Test map">
      {neighborhoods?.features.map((feature) => (
        <button
          key={feature.properties.id}
          onClick={() => onNeighborhoodSelect(feature.properties.id)}
        >
          Haritada seç: {feature.properties.name}
        </button>
      ))}
    </div>
  ),
}))

const feature = (
  id: string,
  district: 'Kadıköy' | 'Üsküdar',
  name: string,
): NeighborhoodFeature => ({
  type: 'Feature',
  geometry: {
    type: 'Polygon',
    coordinates: [[[29, 41], [29.01, 41], [29.01, 41.01], [29, 41.01], [29, 41]]],
  },
  properties: {
    id,
    district,
    municipality_code: id.split(':')[1],
    name,
    population_2025: 1000,
    area_km2: 1,
    population_per_km2: 1000,
    geometry_source: 'test source',
    population_source: 'test source',
    metrics: {
      area_km2_geometry: 1,
      people_per_km2_geometry: 1000,
      osm_building_count_unique: 25,
      osm_buildings_per_km2: 25,
      hospital_road_proxy_km: 1.2,
      fire_station_road_proxy_km: 2.3,
      road_status: 'distance_computed',
      building_data_source: 'test source',
      geometry_source: 'test source',
      afad_hazard_status: 'not_computed_official_mahalle_level',
    },
    scenario_2019: null,
  },
})

const selimiye = feature('Üsküdar:3', 'Üsküdar', 'Selimiye')
if (selimiye.properties.metrics) {
  selimiye.properties.metrics.hospital_road_proxy_km = null
  selimiye.properties.metrics.fire_station_road_proxy_km = null
}

const neighborhoods = [
  feature('Kadıköy:1', 'Kadıköy', 'Acıbadem'),
  feature('Üsküdar:2', 'Üsküdar', 'Altunizade'),
  selimiye,
]

const priorityIndex: PriorityIndexResponse = {
  total_count: 54,
  scored_count: 53,
  unscored_count: 1,
  normalization_note: 'Gösterge değerleri min-max normalize edilir.',
  data_vintage_note: '2019 senaryo ve sonraki veri yılları birlikte kullanılır.',
  disclaimer: 'Deneysel endeks, resmî AFAD risk skoru değildir.',
  profiles: [
    { key: 'balanced', label: 'Dengeli başlangıç', weights: { scenario_impact: 1 / 3, exposure: 1 / 3, access_gap: 1 / 3 }, rationale: 'Eşit başlangıç varsayımı.' },
    { key: 'scenario_emphasis', label: '2019 senaryo etkisi ağırlıklı', weights: { scenario_impact: 0.5, exposure: 0.25, access_gap: 0.25 }, rationale: 'Senaryo ağırlıklı varsayım.' },
    { key: 'exposure_emphasis', label: 'Maruziyet ağırlıklı', weights: { scenario_impact: 0.25, exposure: 0.5, access_gap: 0.25 }, rationale: 'Maruziyet ağırlıklı varsayım.' },
    { key: 'access_emphasis', label: 'Erişim açığı ağırlıklı', weights: { scenario_impact: 0.25, exposure: 0.25, access_gap: 0.5 }, rationale: 'Erişim ağırlıklı varsayım.' },
  ],
  results: [
    {
      neighborhood_id: 'Kadıköy:1',
      district: 'Kadıköy',
      name: 'Acıbadem',
      components: { scenario_impact: 0.8, exposure: 0.7, access_gap: 0.6 },
      score_by_profile: { balanced: 70, scenario_emphasis: 80, exposure_emphasis: 70, access_emphasis: 60 },
      rank_by_profile: { balanced: 1, scenario_emphasis: 1, exposure_emphasis: 2, access_emphasis: 2 },
      rank_min: 1,
      rank_max: 2,
      missing_inputs: [],
    },
    {
      neighborhood_id: 'Üsküdar:2',
      district: 'Üsküdar',
      name: 'Altunizade',
      components: { scenario_impact: 0.6, exposure: 0.7, access_gap: 0.9 },
      score_by_profile: { balanced: 73, scenario_emphasis: 70, exposure_emphasis: 70, access_emphasis: 80 },
      rank_by_profile: { balanced: 2, scenario_emphasis: 2, exposure_emphasis: 1, access_emphasis: 1 },
      rank_min: 1,
      rank_max: 2,
      missing_inputs: [],
    },
    {
      neighborhood_id: 'Üsküdar:3',
      district: 'Üsküdar',
      name: 'Selimiye',
      components: { scenario_impact: 0.4, exposure: 0.5, access_gap: null },
      score_by_profile: { balanced: null, scenario_emphasis: null, exposure_emphasis: null, access_emphasis: null },
      rank_by_profile: { balanced: null, scenario_emphasis: null, exposure_emphasis: null, access_emphasis: null },
      rank_min: null,
      rank_max: null,
      missing_inputs: ['access_gap'],
    },
  ],
}

function collection(features: NeighborhoodFeature[]): NeighborhoodFeatureCollection {
  return {
    type: 'FeatureCollection',
    features,
    metadata: {
      count: features.length,
      district_filter: null,
      notes: [],
    },
  }
}

function response(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

function apiResponse(url: URL): Response {
  if (url.pathname === '/health') {
    return response({ status: 'ok', database: 'ok' })
  }

  if (url.pathname === '/api/v1/priority-index') {
    return response(priorityIndex)
  }

  if (url.pathname.endsWith('/afad-point')) {
    return response({
      neighborhood_id: 'Kadıköy:1',
      neighborhood_name: 'Acıbadem',
      district: 'Kadıköy',
      latitude: 41.0,
      longitude: 29.0,
      parameter: 'PGA_475',
      value: 0.388,
      unit: 'g',
      afad_address_district: 'Kadıköy',
      afad_address_neighborhood: 'Acıbadem Mahallesi',
      queried_at: '2026-12-17T10:00:00Z',
      source_url: 'https://tdth.afad.gov.tr/',
      disclaimer: 'Bu değer yalnızca mahalle içindeki tek temsil noktasına aittir.',
    })
  }

  if (url.pathname === '/api/v1/neighborhoods') {
    const district = url.searchParams.get('district')
    const rows = district
      ? neighborhoods.filter((row) => row.properties.district === district)
      : neighborhoods
    return response(collection(rows))
  }

  if (url.pathname.startsWith('/api/v1/neighborhoods/')) {
    const id = decodeURIComponent(url.pathname.slice('/api/v1/neighborhoods/'.length))
    const selected = neighborhoods.find((row) => row.properties.id === id)
    return selected ? response(selected) : response({ detail: 'Not found' }, 404)
  }

  return response({ detail: 'Not found' }, 404)
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL) =>
      Promise.resolve(apiResponse(new URL(String(input), 'http://localhost'))),
    ),
  )
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('Deprem Atlası', () => {
  it('explains that map colors show relative 2019 scenario counts, not risk density', async () => {
    render(<App />)

    expect(await screen.findByText(/2019 İBB–KRDAE ağır \+ çok ağır bina sayısı tahminlerini karşılaştırır/)).toBeInTheDocument()
    expect(screen.getByText('Görece düşük sayı')).toBeInTheDocument()
    expect(screen.queryByText('Düşük yoğunluk')).not.toBeInTheDocument()
  })

  it('filters neighborhoods by district and opens a selected neighborhood detail', async () => {
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: /Mahalleler/ }))
    const districtSelect = screen.getByRole('combobox', { name: 'İlçe seçimi' })
    await user.selectOptions(districtSelect, 'Kadıköy')

    expect(await screen.findByText('Acıbadem')).toBeInTheDocument()
    expect(screen.queryByText('Altunizade')).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Harita' }))
    await user.click(screen.getByRole('button', { name: 'Haritada seç: Acıbadem' }))

    expect(await screen.findByText('SEÇİLİ MAHALLE · KADIKÖY')).toBeInTheDocument()
    expect(screen.getByText('2025 nüfusu')).toBeInTheDocument()
    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith(
        '/api/v1/neighborhoods/Kad%C4%B1k%C3%B6y%3A1',
        expect.objectContaining({ headers: { Accept: 'application/json' } }),
      )
    })
  })

  it('keeps point-level AFAD data separate from neighborhood analysis', async () => {
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: /Risk analizi/ }))

    expect(await screen.findByText('Gösterge envanteri')).toBeInTheDocument()
    expect(screen.getByText(/AFAD’ın resmî mahalle düzeyi sayısal değeri bu verilerde yok/)).toBeInTheDocument()
    expect(screen.queryByRole('columnheader', { name: /AFAD/ })).not.toBeInTheDocument()
    expect(screen.queryByText('Resmî mahalle verisi yok')).not.toBeInTheDocument()
    expect(screen.queryByText('not_computed_official_mahalle_level')).not.toBeInTheDocument()

    await user.click(screen.getAllByRole('button', { name: /Acıbadem/ })[0])
    expect(await screen.findByText('SEÇİLİ MAHALLE · KADIKÖY')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Temsil noktası için AFAD değerini sorgula' })).toBeInTheDocument()
  })

  it('shows a provisional priority index and lets the user compare weight scenarios', async () => {
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: /Risk analizi/ }))

    expect(await screen.findByText('Göreceli mahalle öncelik endeksi')).toBeInTheDocument()
    expect(screen.getByText('53 / 54')).toBeInTheDocument()
    expect(screen.getByText('2019 senaryo ve sonraki veri yılları birlikte kullanılır.')).toBeInTheDocument()
    expect(screen.getByText('Puanlanmadı')).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'SENARYO AĞIRLIKLI' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'MARUZİYET AĞIRLIKLI' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'ERİŞİM AĞIRLIKLI' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'ERİŞİM BİLEŞENİ / 1' })).toBeInTheDocument()
    expect(screen.getByText('0,80')).toBeInTheDocument()

    await user.selectOptions(screen.getByRole('combobox', { name: 'Ağırlık senaryosu' }), 'scenario_emphasis')

    expect(screen.getByText('2019 senaryo etkisi ağırlıklı')).toBeInTheDocument()
    expect(screen.getByText('80,00')).toBeInTheDocument()
  })

  it('includes the priority-index sensitivity results in the printable report', async () => {
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: /Raporlar/ }))

    expect(await screen.findByText('Öncelik endeksi: ilk 10 mahalle')).toBeInTheDocument()
    expect(screen.getByText('53 / 54 PUANLANDI')).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'Erişim SIRASI' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'MARUZİYET BİLEŞENİ / 1' })).toBeInTheDocument()
    expect(screen.getByText(/Puanlanmayan mahalleler ve nedenleri: Selimiye/)).toBeInTheDocument()
  })

  it('only queries AFAD when requested and labels the returned value as a point sample', async () => {
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: /Mahalleler/ }))
    await screen.findByText('Acıbadem')
    await user.click(screen.getByRole('button', { name: 'Harita' }))
    await user.click(screen.getByRole('button', { name: 'Haritada seç: Acıbadem' }))
    await screen.findByText('SEÇİLİ MAHALLE · KADIKÖY')
    await user.click(screen.getByRole('button', { name: 'Temsil noktası için AFAD değerini sorgula' }))

    expect(await screen.findByText(/0,388 g/)).toBeInTheDocument()
    expect(screen.getByText(/yalnızca mahalle içindeki tek temsil noktasına aittir/)).toBeInTheDocument()
    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith(
        '/api/v1/neighborhoods/Kad%C4%B1k%C3%B6y%3A1/afad-point?attempt=0',
        expect.objectContaining({ headers: { Accept: 'application/json' } }),
      )
    })
  })

  it('shows a visible error when the API cannot be reached', async () => {
    vi.mocked(fetch).mockImplementation((input: RequestInfo | URL) => {
      const url = new URL(String(input), 'http://localhost')
      return Promise.resolve(
        url.pathname === '/health'
          ? response({ detail: 'Database unavailable' }, 503)
          : apiResponse(url),
      )
    })

    render(<App />)

    expect(await screen.findByText('Veri bağlantısı kurulamadı')).toBeInTheDocument()
  })
})
