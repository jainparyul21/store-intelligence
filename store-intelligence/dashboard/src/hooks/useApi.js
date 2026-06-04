import { useState, useEffect, useCallback } from 'react'

// In production (Vercel), set VITE_API_URL to your Render API URL
// Locally, falls back to localhost:8000
const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export function useApi(endpoint, refreshInterval = 30000) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetch_ = useCallback(async () => {
    try {
      const res = await fetch(`${BASE}${endpoint}`)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const json = await res.json()
      setData(json)
      setError(null)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [endpoint])

  useEffect(() => {
    fetch_()
    const id = setInterval(fetch_, refreshInterval)
    return () => clearInterval(id)
  }, [fetch_, refreshInterval])

  return { data, loading, error, refetch: fetch_ }
}
