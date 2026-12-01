import { describe, expect, it } from 'vitest'
import { MAX_SUGGESTIONS, parseInterpretation } from './interpret'

const answer = (interpretation: unknown) => ({ brief: {}, interpretation })

describe('parseInterpretation', () => {
  it('reads the summary, suggestions and questions', () => {
    expect(
      parseInterpretation(
        answer({
          llm_used: true,
          reason: null,
          goal_summary: 'hire a female tennis coach',
          suggested_constraints: ['Female coach'],
          suggested_preferences: ['Evening lessons'],
          questions_to_ask_user: ['What skill level are you?'],
        }),
      ),
    ).toEqual({
      goalSummary: 'hire a female tennis coach',
      suggestedConstraints: ['Female coach'],
      suggestedPreferences: ['Evening lessons'],
      questionsToAsk: ['What skill level are you?'],
    })
  })

  it('is null when the AI step did not run', () => {
    // Without a key the server answers with the user's own words and nothing to offer.
    expect(
      parseInterpretation(answer({ llm_used: false, reason: 'llm_not_configured', goal_summary: 'x', suggested_constraints: ['Female coach'] })),
    ).toBeNull()
  })

  it('is null when there is nothing to offer', () => {
    expect(parseInterpretation(answer({ llm_used: true, goal_summary: 'x', suggested_constraints: [], suggested_preferences: [], questions_to_ask_user: [] }))).toBeNull()
  })

  it('drops blanks, repeats, long and non-text items, and keeps at most three', () => {
    const parsed = parseInterpretation(
      answer({
        llm_used: true,
        goal_summary: 'x',
        suggested_constraints: ['  Female coach ', 'female coach', '', 42, 'a'.repeat(201), 'B', 'C', 'D', 'E'],
      }),
    )
    expect(parsed?.suggestedConstraints).toEqual(['Female coach', 'B', 'C'])
    expect(parsed?.suggestedConstraints).toHaveLength(MAX_SUGGESTIONS)
  })

  it('never throws on a malformed answer', () => {
    for (const bad of [null, undefined, 'x', 3, [], {}, { interpretation: null }, { interpretation: [] }, { interpretation: { llm_used: 'yes' } }]) {
      expect(parseInterpretation(bad)).toBeNull()
    }
  })
})
