import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { ResultItemsTable } from './ResultItemsTable'
import type { ResultItem } from './types'

const item = (changes: Partial<ResultItem> = {}): ResultItem => ({
  label: 'Pickup',
  asked: 'Friday',
  got: 'Friday at 5pm',
  status: 'as_asked',
  reason: null,
  approvedBy: null,
  costCents: null,
  evidence: [],
  verified: true,
  ...changes,
})

const render = (items: ResultItem[], selected: number | null = null) =>
  renderToStaticMarkup(<ResultItemsTable items={items} selected={selected} onShow={() => {}} />)

describe('ResultItemsTable rows', () => {
  it('makes a row with transcript evidence a button, with no separate "Show in transcript" link', () => {
    const html = render([item({ evidence: [3, 4] })])
    expect(html).toContain('<button')
    expect(html).toContain('cr-row-link')
    expect(html).not.toContain('cr-show')
  })

  it('leaves a row with no evidence as plain text', () => {
    const html = render([item({ evidence: [] })])
    expect(html).not.toContain('<button')
    expect(html).toContain('cr-row-body')
  })

  it('marks the selected row as pressed', () => {
    const html = render([item({ evidence: [1] })], 0)
    expect(html).toContain('aria-pressed="true"')
  })

  it('tells screen readers the row opens the transcript', () => {
    const html = render([item({ evidence: [1] })])
    expect(html).toContain('Show in transcript')
  })
})

describe('ResultItemsTable unverified rows', () => {
  it('tags an unverified as-asked row "Not found in transcript"', () => {
    const html = render([item({ verified: false })])
    expect(html).toContain('Not found in transcript')
  })

  it('tags an unverified not-met row "Not discussed on the call", struck through like a change', () => {
    // Regression: the window seat the business never answered about was missing from the page.
    const html = render([
      item({ label: 'Nice to have', asked: 'Window seat', got: 'Not confirmed on the call', status: 'not_met', verified: false }),
    ])
    expect(html).toContain('Not discussed on the call')
    expect(html).not.toContain('Not found in transcript')
    expect(html).toContain('<s>Window seat</s>')
    expect(html).toContain('cr-row-changed')
  })
})
