import { expect, test } from 'vitest'
import { readingMinutes } from './reading-time'

test.each([
  ['', 1],
  ['a few words', 1],
  ['word '.repeat(690), 3],
  ['  spaced \n\n out ', 1],
])('reading time of %j', (text, minutes) => {
  expect(readingMinutes(text)).toBe(minutes)
})
