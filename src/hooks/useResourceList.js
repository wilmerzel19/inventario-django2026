import { useCallback, useEffect, useState } from 'react'
import { resources } from '../lib/api'

export default function useResourceList(name, enabled = true) {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const reload = useCallback(async () => {
    if (!enabled) return []
    setLoading(true)
    try {
      const value = await resources.list(name)
      const rows = Array.isArray(value) ? value : value?.results || []
      setData(rows)
      return rows
    } finally { setLoading(false) }
  }, [name, enabled])
  useEffect(() => { if (enabled) reload(); else { setData([]); setLoading(false) } }, [enabled, reload])
  return { data, setData, loading, reload }
}
