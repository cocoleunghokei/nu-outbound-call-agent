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
