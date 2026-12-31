import { useState } from 'react'
import { chooseFolder, scanFolder, type Scan } from './lib/backend'
import { formatBytes } from './lib/format'

/** Example: shows what takes up the most space in a folder. Replace it with your own. */
export function App() {
  const [folder, setFolder] = useState<string>()
  const [scan, setScan] = useState<Scan>()
  const [error, setError] = useState<string>()
  const [busy, setBusy] = useState(false)

  async function choose() {
    setBusy(true)
    try {
      const chosen = await chooseFolder()
      if (!chosen) return
      setFolder(chosen)
      setScan(undefined)
      setError(undefined)
      setScan(await scanFolder(chosen))
    } catch (problem) {
      setError(String(problem))
    } finally {
      setBusy(false)
    }
  }

  const largest = scan?.entries[0]?.bytes || 1
  return (
    <main>
      <header>
        <h1>What's using space?</h1>
        <button onClick={choose} disabled={busy}>
          Choose a folder
        </button>
      </header>
      {folder && <p className="muted">{folder}</p>}
      {folder && busy && <p role="status">Adding it up…</p>}
      {error && <p role="alert">{error}</p>}
      {scan?.entries.length === 0 && <p>This folder is empty.</p>}
      <ul>
        {scan?.entries.slice(0, 100).map((entry) => (
          <li key={entry.name}>
            <span className="name">{entry.name}</span>
            <span className="muted">{formatBytes(entry.bytes)}</span>
            <span className="bar" style={{ width: `${(100 * entry.bytes) / largest}%` }} />
          </li>
        ))}
      </ul>
      {!!scan?.problems.length && (
        <details>
          <summary>{scan.problems.length} files couldn't be read</summary>
          <pre>{scan.problems.slice(0, 100).join('\n')}</pre>
        </details>
      )}
    </main>
  )
}
