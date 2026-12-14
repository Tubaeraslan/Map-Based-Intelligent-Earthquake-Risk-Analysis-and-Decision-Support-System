import { useEffect, useState } from 'react'
import { requestJson } from '../services/api'
import type { ResourceState } from '../types'

export function useApiResource<T>(path: string | null): ResourceState<T> {
  const [result, setResult] = useState<{ path: string; state: ResourceState<T> } | null>(null)

  useEffect(() => {
    if (!path) return

    const controller = new AbortController()
    requestJson<T>(path, controller.signal).then(
      (data) => setResult({ path, state: { status: 'success', data, error: null } }),
      (error: unknown) => {
        if (controller.signal.aborted) return
        setResult({
          path,
          state: {
            status: 'error',
            data: null,
            error: error instanceof Error ? error.message : 'Bilinmeyen API hatası.',
          },
        })
      },
    )

    return () => controller.abort()
  }, [path])

  if (!path) return { status: 'idle', data: null, error: null }
  return result?.path === path
    ? result.state
    : {
        status: 'loading',
        data: null,
        error: null,
      }
}