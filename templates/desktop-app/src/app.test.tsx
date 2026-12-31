import { clearMocks, mockIPC } from '@tauri-apps/api/mocks'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test } from 'vitest'
import { App } from './app'
import { formatBytes } from './lib/format'

afterEach(() => {
  cleanup()
  clearMocks()
})

/** Stands in for the Rust side. */
async function choose(folder: string | null, scan: () => unknown) {
  mockIPC((command, args) => {
    if (command === 'plugin:dialog|open') return folder
    expect([command, args]).toEqual(['scan_folder', { folder }])
    return scan()
  })
  render(<App />)
  await userEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))
}

test('shows the entries and what was skipped', async () => {
  await choose('/photos', () => ({
    entries: [
      { name: 'big.mov', bytes: 2_500_000 },
      { name: 'small.txt', bytes: 20 },
    ],
    problems: ['/photos/private: denied'],
  }))
  expect(await screen.findByText('big.mov')).toBeTruthy()
  expect(screen.getByText('2.5 MB')).toBeTruthy()
  expect(screen.getByText("1 files couldn't be read")).toBeTruthy()
})

test('shows an error, and can be tried again', async () => {
  await choose('/gone', () => {
    throw "can't read /gone"
  })
  expect((await screen.findByRole('alert')).textContent).toBe("can't read /gone")
  expect(screen.getByRole<HTMLButtonElement>('button').disabled).toBe(false)
})

test('closing the picker changes nothing', async () => {
  await choose(null, () => expect.unreachable())
  expect(screen.queryByRole('alert')).toBeNull()
  expect(screen.getByRole<HTMLButtonElement>('button').disabled).toBe(false)
})

test.each([
  [0, '0 B'],
  [999, '999 B'],
  [1500, '1.5 KB'],
  [99_960, '100 KB'],
  [999_600, '1.0 MB'],
  [5e15, '5000 TB'],
])('%d bytes is shown as %s', (bytes, text) => {
  expect(formatBytes(bytes)).toBe(text)
})
