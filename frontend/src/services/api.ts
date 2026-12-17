import type { District, OSMFeatureLayer } from '../types'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

export class ApiError extends Error {
  readonly status?: number

  constructor(message: string, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function requestJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: { Accept: 'application/json' },
      signal,
    })
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') throw error
    throw new ApiError('Veri sunucusuna ulaşılamıyor.')
  }

  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = typeof body === 'object' && body !== null && 'detail' in body
      ? String(body.detail)
      : `Veri isteği başarısız oldu (HTTP ${response.status}).`
    throw new ApiError(detail, response.status)
  }
  return body as T
}

export function neighborhoodsPath(district?: District): string {
  const query = district ? `?district=${encodeURIComponent(district)}` : ''
  return `/api/v1/neighborhoods${query}`
}

export function neighborhoodDetailPath(id: string): string {
  return `/api/v1/neighborhoods/${encodeURIComponent(id)}`
}

export function afadPointPath(id: string): string {
  return `/api/v1/neighborhoods/${encodeURIComponent(id)}/afad-point`
}

export function osmLayerPath(
  layer: OSMFeatureLayer,
  bbox: [number, number, number, number],
  facilityType?: 'hospital' | 'fire_station',
  limit = 1000,
): string {
  const query = new URLSearchParams({
    bbox: bbox.map((coordinate) => coordinate.toFixed(5)).join(','),
    limit: String(limit),
  })
  if (layer === 'facilities' && facilityType) query.set('facility_type', facilityType)
  return `/api/v1/layers/${layer}?${query.toString()}`
}

export const healthPath = '/health'
export const priorityIndexPath = '/api/v1/priority-index'