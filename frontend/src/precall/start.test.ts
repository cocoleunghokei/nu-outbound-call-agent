import { describe, expect, it, vi } from 'vitest'
import { ApiError, NETWORK_ERROR, type ApiClient, type BriefResponse } from './api'
import { chatReducer, initialChatState, type ChatAction, type ChatContext } from './chat'
import { contractExampleBrief } from './contractExample'
import { fakeProfile, fakeTemplates } from './fakeBriefs'
import {
  apiStarter,
  CALL_NOT_PLACED,
  demoStarter,
  describeError,
  emptySession,
  isCallRouteMissing,
  isDefiniteRefusal,
  reviewView,
  profileRequired,
  singleFlight,
  type SaveSession,
} from './start'
import type { Brief } from './types'

const BRIEF_ID = '00000000-0000-4000-8000-000000000001'
const OPENING = "Hi, I'm an AI assistant calling on behalf of Alex. This call is transcribed. Book a table for 4 under Alex."

function saved(brief: Brief, patch: Partial<BriefResponse> = {}): BriefResponse {
  return { brief_id: BRIEF_ID, brief, missing_fields: [], opening_line: OPENING, created_at: '2026-11-09T12:00:00+00:00', ...patch }
}

const routeMissing = () => new ApiError('not_found', 'Not Found', 404, false)

function fakeClient(overrides: Partial<ApiClient> = {}) {
  const client = {
    createBrief: vi.fn<ApiClient['createBrief']>(async (brief) => saved(brief)),
    getBrief: vi.fn<ApiClient['getBrief']>(),
    replaceBrief: vi.fn<ApiClient['replaceBrief']>(async (_id, brief) => saved(brief)),
    startCall: vi.fn<ApiClient['startCall']>(async () => ({ call_id: 'call-1' })),
    interpretGoal: vi.fn<ApiClient['interpretGoal']>(async () => null),
    ...overrides,
  }
  return client
}

/** Deterministic Idempotency-Keys: key-1, key-2, ... */
function keys() {
  let n = 0
  return () => `key-${++n}`
}

describe('apiStarter (Start in API mode)', () => {
  it('saves with POST /briefs, then hands the brief_id to POST /calls', async () => {
    const client = fakeClient()
    const { result, session } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(client.createBrief).toHaveBeenCalledWith(contractExampleBrief, 'key-1')
    expect(client.startCall).toHaveBeenCalledWith(BRIEF_ID, 'key-2')
    expect(result).toMatchObject({ kind: 'started', callId: 'call-1', server: { missing_fields: [], opening_line: OPENING } })
    expect(session.briefId).toBe(BRIEF_ID)
  })

  it('profileRequired is the result for Start before onboarding; nothing is sent', () => {
    expect(profileRequired()).toMatchObject({ kind: 'profile_required', server: null, message: /Set up your profile/ })
  })

  it("blocks Start when the server says something is missing, even if the local check didn't", async () => {
    const client = fakeClient({
      createBrief: vi.fn(async (brief: Brief) => saved(brief, { missing_fields: ['calling_name'], opening_line: null })),
    })
    const { result } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(result.kind).toBe('blocked')
    if (result.kind !== 'blocked') return
    expect(result.server.missing_fields).toEqual(['calling_name'])
    expect(result.message).toMatch(/^I can't call yet\. Still needed: /)
    expect(client.startCall).not.toHaveBeenCalled()
  })

  it.each([
    ['404 from FastAPI', routeMissing()],
    ['405', new ApiError('method_not_allowed', 'Method Not Allowed', 405, false)],
  ])('says "saved, not connected" when POST /calls is not there (%s)', async (_label, error) => {
    const info = vi.spyOn(console, 'info').mockImplementation(() => {})
    const client = fakeClient({ startCall: vi.fn(async () => Promise.reject(error)) })
    const { result } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(result).toMatchObject({ kind: 'saved_not_connected', briefId: BRIEF_ID })
    expect(info).toHaveBeenCalledWith(expect.stringContaining('POST /calls'), BRIEF_ID)
    info.mockRestore()
  })

  // Regression (#59 review): no answer from POST /calls was read as "route not deployed",
  // so the chat said nothing was dialed while a real call could be ringing; a new Start
  // then called the business twice.
  it('says the call may have started when POST /calls gets no answer, and Start again replays it', async () => {
    const startCall = vi
      .fn<ApiClient['startCall']>()
      .mockRejectedValueOnce(new ApiError(NETWORK_ERROR, 'offline', 0, true))
      .mockImplementation(async () => ({ call_id: 'call-1' }))
    const client = fakeClient({ startCall })
    const start = apiStarter(client, keys())
    const first = await start(contractExampleBrief, emptySession)
    expect(first.result.kind).toBe('error')
    if (first.result.kind !== 'error') return
    expect(first.result.message).toMatch(/may have started/)
    const second = await start(contractExampleBrief, first.session)
    expect(second.result).toMatchObject({ kind: 'started', callId: 'call-1' })
    expect(startCall.mock.calls.map((c) => c[1])).toEqual(['key-2', 'key-2'])
  })

  it("surfaces the server's message when saving fails (invalid_phone)", async () => {
    const error = new ApiError('invalid_phone', "I can't call emergency numbers.", 422, false)
    const client = fakeClient({ createBrief: vi.fn(async () => Promise.reject(error)) })
    const { result, session } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(result.kind).toBe('error')
    if (result.kind !== 'error') return
    expect(result.message).toContain("I can't call emergency numbers.")
    expect(session.briefId).toBeNull()
    expect(client.startCall).not.toHaveBeenCalled()
  })

  it('a real error from POST /calls is shown, not treated as "not connected"', async () => {
    const error = new ApiError('brief_not_found', 'Brief not found', 404, false)
    const client = fakeClient({ startCall: vi.fn(async () => Promise.reject(error)) })
    const { result } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(result).toMatchObject({ kind: 'error', message: "I couldn't start the call: Brief not found" })
  })

  it('retrying the same save after a failure reuses its Idempotency-Key', async () => {
    const createBrief = vi
      .fn<ApiClient['createBrief']>()
      .mockRejectedValueOnce(new ApiError('database_unavailable', 'Database is unavailable', 503, true))
      .mockImplementation(async (brief) => saved(brief))
    const client = fakeClient({ createBrief })
    const start = apiStarter(client, keys())
    const first = await start(contractExampleBrief, emptySession)
    expect(first.result.kind).toBe('error')
    await start(contractExampleBrief, first.session)
    expect(createBrief.mock.calls.map((c) => c[1])).toEqual(['key-1', 'key-1'])
  })

  it('retrying Start after POST /calls failed does not save again and reuses the call key', async () => {
    const startCall = vi
      .fn<ApiClient['startCall']>()
      .mockRejectedValueOnce(new ApiError('internal', 'Internal server error', 500, true))
      .mockResolvedValue({ call_id: 'call-1' })
    const client = fakeClient({ startCall })
    const start = apiStarter(client, keys())
    const first = await start(contractExampleBrief, emptySession)
    // A 5xx can come after the call was placed, so it never says the call didn't start.
    expect(first.result).toMatchObject({ kind: 'error', message: expect.stringMatching(/may have started/) })
    const second = await start(contractExampleBrief, first.session)
    expect(second.result.kind).toBe('started')
    expect(client.createBrief).toHaveBeenCalledTimes(1)
    expect(startCall.mock.calls.map((c) => c[1])).toEqual(['key-2', 'key-2'])
  })

  it('a 201 with status "failed" is an error, not a started call, and the retry uses a new key', async () => {
    const startCall = vi
      .fn<ApiClient['startCall']>()
      .mockResolvedValueOnce({ call_id: 'call-1', status: 'failed' })
      .mockResolvedValue({ call_id: 'call-2', status: 'dialing' })
    const client = fakeClient({ startCall })
    const start = apiStarter(client, keys())
    const first = await start(contractExampleBrief, emptySession)
    expect(first.result).toMatchObject({
      kind: 'error',
      message: "The call didn't go through, so nobody was called. Tap Start to try again.",
      error: { code: CALL_NOT_PLACED, retryable: true },
    })
    const second = await start(contractExampleBrief, first.session)
    expect(second.result).toMatchObject({ kind: 'started', callId: 'call-2' })
    expect(client.createBrief).toHaveBeenCalledTimes(1)
    expect(startCall.mock.calls.map((c) => c[1])).toEqual(['key-2', 'key-3'])
  })

  it('a call still being checked (creation_uncertain) opens like a started call', async () => {
    const client = fakeClient({ startCall: vi.fn(async () => ({ call_id: 'call-1', status: 'creation_uncertain' })) })
    const { result } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(result).toMatchObject({ kind: 'started', callId: 'call-1' })
  })

  it('an edit after an earlier save is a PATCH to the same brief, with a new key', async () => {
    const client = fakeClient({ startCall: vi.fn(async () => Promise.reject(routeMissing())) })
    vi.spyOn(console, 'info').mockImplementation(() => {})
    const start = apiStarter(client, keys())
    const first = await start(contractExampleBrief, emptySession)
    const edited: Brief = { ...contractExampleBrief, fallbacks: [{ text: 'Saturday same time' }] }
    await start(edited, first.session)
    expect(client.createBrief).toHaveBeenCalledTimes(1)
    expect(client.replaceBrief).toHaveBeenCalledWith(BRIEF_ID, edited, 'key-3')
    vi.restoreAllMocks()
  })
})

describe('demoStarter', () => {
  it('only logs the brief and reports a started call', async () => {
    const info = vi.spyOn(console, 'info').mockImplementation(() => {})
    const session: SaveSession = emptySession
    await expect(demoStarter(contractExampleBrief, session)).resolves.toEqual({
      result: { kind: 'started', server: null, callId: null },
      session,
    })
    expect(info).toHaveBeenCalledOnce()
    info.mockRestore()
  })
})

describe('singleFlight (no double submit)', () => {
  it('ignores a second call while the first is still running', async () => {
    let finish: (value: string) => void = () => {}
    const work = vi.fn(() => new Promise<string>((resolve) => (finish = resolve)))
    const guarded = singleFlight(work)
    const first = guarded()
    await expect(guarded()).resolves.toBeNull()
    finish('done')
    await expect(first).resolves.toBe('done')
    expect(work).toHaveBeenCalledTimes(1)
    // Once finished, the next tap goes through again.
    void guarded()
    expect(work).toHaveBeenCalledTimes(2)
  })

  it('a double tap on Start sends one save and one call', async () => {
    const client = fakeClient()
    const guarded = singleFlight(apiStarter(client, keys()))
    const [a, b] = await Promise.all([guarded(contractExampleBrief, emptySession), guarded(contractExampleBrief, emptySession)])
    expect(b).toBeNull()
    expect(a?.result.kind).toBe('started')
    expect(client.createBrief).toHaveBeenCalledTimes(1)
    expect(client.startCall).toHaveBeenCalledTimes(1)
  })
})

describe('reviewView (server wins)', () => {
  const local = { missing_fields: [], opening_line: 'local line' }
  const server = { briefJson: JSON.stringify(contractExampleBrief), missing_fields: ['calling_name'], opening_line: null }

  it("uses the server's check for the brief it checked", () => {
    expect(reviewView(contractExampleBrief, local, server)).toEqual({ missing_fields: ['calling_name'], opening_line: null })
  })

  it('falls back to the local preview once the brief was edited', () => {
    const edited: Brief = { ...contractExampleBrief, goal: 'Something else' }
    expect(reviewView(edited, local, server)).toBe(local)
    expect(reviewView(contractExampleBrief, local, null)).toBe(local)
  })
})

describe('isCallRouteMissing and describeError', () => {
  it('only treats a missing route as "not connected", never no answer', () => {
    expect(isCallRouteMissing(routeMissing())).toBe(true)
    expect(isCallRouteMissing(new ApiError(NETWORK_ERROR, 'x', 0, true))).toBe(false)
    expect(isCallRouteMissing(new ApiError('http_404', 'x', 404, false))).toBe(true)
    expect(isCallRouteMissing(new ApiError('brief_not_found', 'x', 404, false))).toBe(false)
    expect(isCallRouteMissing(new ApiError('invalid_phone', 'x', 422, false))).toBe(false)
  })

  it('uses plain words for sign-in and connection problems', () => {
    expect(describeError(new ApiError('unauthenticated', 'Missing or invalid credentials', 401, false), 'save')).toMatch(/signed out/)
    expect(describeError(new ApiError(NETWORK_ERROR, 'x', 0, true), 'save')).toMatch(/couldn't reach the server/)
    expect(describeError(new ApiError('brief_in_use', 'A call already started from this brief', 409, false), 'save')).toMatch(/Restart/)
  })

  it('tells a definite server refusal apart from a lost answer on Start', () => {
    // A 503 the server chose, with its own code and retryable: false: nothing was dialed.
    const notConfigured = new ApiError('calls_not_configured', "Calling isn't set up on the server yet", 503, false)
    expect(isDefiniteRefusal(notConfigured)).toBe(true)
    const message = describeError(notConfigured, 'start')
    expect(message).toMatch(/nothing was dialed/)
    expect(message).not.toMatch(/may have started/)
    // Any other definite 5xx keeps the server's words instead of the "may have started" hedge.
    expect(describeError(new ApiError('unsafe_assistant_config', 'The assistant config failed a safety check.', 500, false), 'start'))
      .toBe("I couldn't start the call: The assistant config failed a safety check.")
    // A proxy error or a retryable failure still may have started the call: keep the hedge.
    for (const lost of [
      new ApiError('http_502', 'The server answered with an error (HTTP 502).', 502, true),
      new ApiError('database_unavailable', 'Database is not configured', 503, true),
      new ApiError(NETWORK_ERROR, 'x', 0, true),
    ]) {
      expect(isDefiniteRefusal(lost)).toBe(false)
      expect(describeError(lost, 'start')).toMatch(/may have started/)
    }
  })
})

describe('chat reducer: Start outcomes from the API', () => {
  const ctx: ChatContext = { profile: fakeProfile, templates: fakeTemplates }
  const reduce = chatReducer(ctx)
  const send = (text: string): ChatAction => ({ type: 'send', text })
  const done = (label: string): ChatAction => ({ type: 'list_done', label })
  const ready = [
    { type: 'pick_custom' } as ChatAction,
    send('Ask if they can hold a cake for pickup tomorrow'),
    send('Sunrise Bakery'),
    send('617 555 0122'),
    done('Nothing specific'),
    done('Nothing'),
    send('Any cake they have ready'),
    done("That's all"),
  ].reduce(reduce, initialChatState(ctx))

  it('"saved, not connected" locks the review without claiming a call', () => {
    const s = reduce(ready, { type: 'saved_not_connected' })
    expect(s.stage).toBe('started')
    expect(s.startOutcome).toBe('saved')
    expect(s.messages[s.messages.length - 1]?.text).toBe("Saved your brief. Calling isn't connected yet, so I haven't dialed.")
    expect(reduce(s, { type: 'saved_not_connected' })).toBe(s)
  })

  it('a started call is marked as calling', () => {
    expect(reduce(ready, { type: 'start' }).startOutcome).toBe('calling')
  })

  it('a note adds an agent message and leaves the review open', () => {
    const s = reduce(ready, { type: 'note', text: 'I can’t call yet.' })
    expect(s.stage).toBe('draft_ready')
    expect(s.messages[s.messages.length - 1]).toMatchObject({ from: 'agent', text: 'I can’t call yet.' })
    expect(reduce(ready, { type: 'note', text: '  ' })).toBe(ready)
  })

  it('a restart clears the outcome', () => {
    const s = reduce(reduce(ready, { type: 'saved_not_connected' }), { type: 'restart' })
    expect(s.startOutcome).toBeNull()
  })
})


describe('apiStarter with questions from the server', () => {
  const question = {
    item: 'at 7pm',
    list: 'constraints' as const,
    question: 'You wrote "at 7pm". Is 7pm the latest you would accept, or the only time that works?',
    answers: [{ label: '7pm or earlier', rules: [{ kind: 'time' as const, latest: '19:00' }], text: null }],
  }

  it('saves, then stops and hands the questions to the chat without dialing', async () => {
    const client = fakeClient({
      createBrief: vi.fn(async (brief: Brief) => saved(brief, { clarifications: [question] })),
    })
    const { result, session } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(result).toMatchObject({ kind: 'clarify', questions: [question], server: { missing_fields: [] } })
    expect(client.startCall).not.toHaveBeenCalled()
    expect(session.briefId).toBe(BRIEF_ID) // the plan is saved, so the next Start is a PATCH
  })

  it('dials once the server has no more questions', async () => {
    const client = fakeClient({
      createBrief: vi.fn(async (brief: Brief) => saved(brief, { clarifications: [question] })),
      replaceBrief: vi.fn(async (_id: string, brief: Brief) => saved(brief, { clarifications: [] })),
    })
    const starter = apiStarter(client, keys())
    const first = await starter(contractExampleBrief, emptySession)
    const answered = { ...contractExampleBrief, constraints: [{ text: 'at 7pm', rules: [] }] }
    const second = await starter(answered, first.session)
    expect(client.replaceBrief).toHaveBeenCalledTimes(1)
    expect(second.result.kind).toBe('started')
    expect(client.startCall).toHaveBeenCalledTimes(1)
  })

  it('asks nothing when the server sends no questions field at all', async () => {
    const client = fakeClient()
    const { result } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(result.kind).toBe('started')
  })

  it('still reports a missing field before it asks anything', async () => {
    const client = fakeClient({
      createBrief: vi.fn(async (brief: Brief) =>
        saved(brief, { missing_fields: ['calling_name'], opening_line: null, clarifications: [question] }),
      ),
    })
    const { result } = await apiStarter(client, keys())(contractExampleBrief, emptySession)
    expect(result.kind).toBe('blocked')
  })
})
