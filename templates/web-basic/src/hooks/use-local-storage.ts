import { useEffect, useState } from 'react'

function read<T>(key: string, initial: T): T {
  try {
    const stored = localStorage.getItem(key)
    return stored === null ? initial : (JSON.parse(stored) as T)
  } catch {
    return initial
  }
}

/** useState that survives page reloads. Values must be JSON-serializable. */
export function useLocalStorage<T>(key: string, initial: T) {
  const [value, setValue] = useState<T>(() => read(key, initial))

  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(value))
    } catch {
      // Storage can be full or blocked; the app still works for this visit.
    }
  }, [key, value])

  return [value, setValue] as const
}
