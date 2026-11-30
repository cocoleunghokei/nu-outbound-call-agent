/**
 * What the server's AI step makes of a custom call's goal (`POST /briefs/interpret`, PC-3):
 * a short summary, must-haves and nice-to-haves the goal implies, and details the business
 * will likely ask for. The chat offers the suggestions as one-tap chips, so the questions it asks
 * are about this request and not generic.
 *
 * Pure, no network. The parser never throws: anything malformed becomes "no suggestions", so a
 * bad answer from the server can never get in the way of the chat.
 */

/** What the chat does with a custom goal's interpretation. Lists hold at most `MAX_SUGGESTIONS`. */
export interface Interpretation {
  goalSummary: string
  suggestedConstraints: string[]
  suggestedPreferences: string[]
  /** Details the business will likely need that the goal doesn't give, as short questions. */
  questionsToAsk: string[]
}

export const MAX_SUGGESTIONS = 3
const MAX_TEXT = 200

/** Reads one AI step at a time; null means "nothing to offer" (no key, failed, or demo mode). */
export type Interpreter = (request: InterpretRequest) => Promise<Interpretation | null>

/** The draft so far, as `POST /briefs/interpret` takes it (the chat's `CallDraft`, custom calls only). */
export interface InterpretRequest {
  goal: string
  business_name: string
  phone_e164: string
}

const isRecord = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)

function strings(raw: unknown): string[] {
  if (!Array.isArray(raw)) return []
  const seen = new Set<string>()
  const out: string[] = []
  for (const item of raw) {
    if (typeof item !== 'string') continue
    const text = item.trim()
    if (text === '' || text.length > MAX_TEXT || seen.has(text.toLowerCase())) continue
    seen.add(text.toLowerCase())
    out.push(text)
  }
  return out.slice(0, MAX_SUGGESTIONS)
}

/**
 * The `interpretation` object of the server's answer, or null when the AI step didn't run
 * (`llm_used` false: its summary is just the user's own words) or the answer is unusable.
 */
export function parseInterpretation(body: unknown): Interpretation | null {
  const raw = isRecord(body) ? body.interpretation : undefined
  if (!isRecord(raw) || raw.llm_used !== true) return null
  const goalSummary = typeof raw.goal_summary === 'string' ? raw.goal_summary.trim() : ''
  const result: Interpretation = {
    goalSummary,
    suggestedConstraints: strings(raw.suggested_constraints),
    suggestedPreferences: strings(raw.suggested_preferences),
    questionsToAsk: strings(raw.questions_to_ask_user),
  }
  const empty =
    result.suggestedConstraints.length === 0 && result.suggestedPreferences.length === 0 && result.questionsToAsk.length === 0
  return empty ? null : result
}
