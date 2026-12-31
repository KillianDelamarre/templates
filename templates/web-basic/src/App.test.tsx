import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { expect, test } from 'vitest'
import { App } from './App'

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

test('checklist items can be added, completed, deleted and survive a reload', async () => {
  const user = userEvent.setup()
  const view = renderAt('/')
  await user.type(screen.getByLabelText('New item'), 'Ship it{Enter}')
  await user.click(screen.getByRole('checkbox', { name: 'Ship it' }))

  view.unmount()
  renderAt('/')
  expect(screen.getByRole('checkbox', { name: 'Ship it' })).toBeChecked()

  await user.click(screen.getByRole('button', { name: 'Delete Ship it' }))
  expect(screen.getByText('Nothing here yet.')).toBeInTheDocument()
})

test('navigation reaches the about page', async () => {
  renderAt('/')
  await userEvent.click(screen.getByRole('link', { name: 'About' }))
  expect(screen.getByRole('heading', { name: 'About' })).toBeInTheDocument()
})

test('unknown URLs show the not-found page', () => {
  renderAt('/nope')
  expect(screen.getByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
})
