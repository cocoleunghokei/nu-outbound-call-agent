import { describe, expect, it } from 'vitest'
import { disclosureLabel, fieldLabel, formatCents, isChange } from './format'
import type { ResultItem } from './types'

describe('labels for keys that come from the server', () => {
  it('uses the known labels', () => {
    expect(fieldLabel('date_of_birth')).toBe('Date of birth')
    expect(disclosureLabel('spoken')).toBe('Said on the call')
  })

  it('never reads Object.prototype, so "__proto__" or "constructor" cannot blank the page', () => {
    expect(fieldLabel('__proto__')).toBe('  proto  ')
    expect(fieldLabel('constructor')).toBe('constructor')
    expect(typeof fieldLabel('toString')).toBe('string')
    expect(disclosureLabel('__proto__')).toBe('Unknown')
  })

  it('shows unknown field keys as written, with underscores as spaces', () => {
    expect(fieldLabel('loyalty_number')).toBe('loyalty number')
  })
})

const row = (changes: Partial<ResultItem> = {}): ResultItem => ({
  label: 'Cake',
  asked: 'Mochi cake',
  got: 'Marshmallow cake',
  status: 'changed',
  reason: null,
  approvedBy: null,
  costCents: null,
  evidence: [],
  verified: true,
  ...changes,
})

describe('asked-vs-got rows', () => {
  it('counts a status this version does not know as a change', () => {
    expect(isChange(row({ status: 'something_new' }))).toBe(true)
    expect(isChange(row({ status: 'as_asked' }))).toBe(false)
  })

  it('formats cents as dollars', () => {
    expect(formatCents(300)).toBe('$3.00')
    expect(formatCents(1250)).toBe('$12.50')
    expect(formatCents(5)).toBe('$0.05')
  })
})
