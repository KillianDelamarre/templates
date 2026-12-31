import { useEffect, useState } from 'react'
import { enabled } from '@/lib/settings'

/** Opens when someone clicks the extension's icon. */
export function App() {
  const [on, setOn] = useState<boolean>()

  useEffect(() => {
    void enabled.getValue().then(setOn)
    return enabled.watch(setOn)
  }, [])

  if (on === undefined) return null
  return (
    <main>
      <h1>{browser.runtime.getManifest().name}</h1>
      <label>
        <input
          type="checkbox"
          checked={on}
          onChange={(event) => {
            setOn(event.target.checked)
            void enabled.setValue(event.target.checked)
          }}
        />
        Show reading time on Wikipedia
      </label>
    </main>
  )
}
