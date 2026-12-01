import { Fragment, useEffect, useReducer, useRef, useState, type FormEvent, type KeyboardEvent, type ReactNode } from 'react'
import './ChatHome.css'
import { ReviewCard } from './ReviewCard'
import { TemplateForm } from './TemplateForm'
import { chatReducer, completedDraft, initialChatState, reviewOf, type ChatAction, type ChatContext } from './chat'
import type { Interpreter } from './interpret'
import { emptySession, reviewView, singleFlight, type SaveSession, type ServerCheck, type Starter } from './start'

interface ChatHomeProps {
  context: ChatContext
  /**
   * Runs Start for the reviewed brief (PC-6): `demoStarter` logs it, the API
   * starter saves it and hands it to `POST /calls`. See `start.ts`.
   */
  starter: Starter
  /** Small top-bar note, e.g. "Demo mode (fake data)". Hidden when null. */
  modeNote?: { text: string; title: string } | null
  /**
   * Called once Start has placed the call, with `POST /calls`' `call_id` (null in demo
   * mode). The app opens the live screen from it.
   */
  onCallStarted?: (callId: string | null) => void
  /**
   * Reads a custom call's goal with the server's AI step, so the must-have and nice-to-have
   * questions come with ideas about this request. Absent in demo mode; failures are ignored.
   */
  interpreter?: Interpreter
  /** Called when Start needs the profile first (ON-8); the app opens the onboarding form. */
  onProfileRequired?: () => void
  /** Rendered over the chat (the onboarding form), inside this screen's styles. */
  overlay?: ReactNode
}

/**
 * The chat home (PC-1): the screen an onboarded user lands on, and where every
 * call starts. All behaviour lives in `chat.ts`; this component only renders
 * the state and sends user actions. Visual design follows Harper's prototype
 * (`public/prototype/`).
 */
export function ChatHome({ context, starter, interpreter, modeNote = null, onCallStarted, onProfileRequired, overlay }: ChatHomeProps) {
  const [reducer] = useState(() => chatReducer(context))
  const [state, dispatch] = useReducer(reducer, context, initialChatState)
  const [text, setText] = useState('')
  // Start in flight (no double submit), and the server's check of the saved brief.
  const [busy, setBusy] = useState(false)
  const [server, setServer] = useState<ServerCheck | null>(null)
  const [runStarter] = useState(() =>
    singleFlight((run: Starter, ...args: Parameters<Starter>) => run(...args)),
  )
  // What has been saved for this draft, and which draft it is; both reset on "restart".
  const session = useRef<SaveSession>(emptySession)
  const draftGeneration = useRef(0)
  const feedEnd = useRef<HTMLDivElement>(null)
  const formTop = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    // The form is tall: show its top, not its bottom.
    if (state.stage === 'form') formTop.current?.scrollIntoView?.({ block: 'start' })
    else feedEnd.current?.scrollIntoView?.({ block: 'end' })
  }, [state.messages.length, state.stage])

  useEffect(() => {
    if (state.awaiting) input.current?.focus()
  }, [state.awaiting])

  // Grow the box with the text (up to the CSS max-height, then it scrolls) and shrink it again
  // after a send.
  useEffect(() => {
    const box = input.current
    if (!box) return
    box.style.height = 'auto'
    box.style.height = `${box.scrollHeight}px`
  }, [text])

  // Once a custom call has its goal, business and number, ask the server's AI step what the
  // request implies. Not awaited by the chat: the plain questions are already on screen, and
  // the ideas arrive as chips if and when they come. One ask per distinct draft.
  const asked = useRef<string | null>(null)
  const { goal, business_name, phone_e164, template_key } = state.draft
  useEffect(() => {
    if (!interpreter || state.stage !== 'collecting' || template_key !== null) return
    if (!goal || !business_name || !phone_e164) return
    const key = JSON.stringify([goal, business_name, phone_e164])
    if (asked.current === key) return
    asked.current = key
    const generation = draftGeneration.current
    void interpreter({ goal, business_name, phone_e164 })
      .then((interpretation) => {
        // Dropped if the user restarted, or asked for something else, while it was thinking.
        if (interpretation && generation === draftGeneration.current && asked.current === key) {
          dispatch({ type: 'interpreted', interpretation })
        }
      })
      .catch(() => {}) // no key, rate limited or offline: the plain questions are enough
  }, [interpreter, state.stage, goal, business_name, phone_e164, template_key])

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (text.trim() === '') return
    dispatch({ type: 'send', text })
    setText('')
  }

  /** Enter sends; Shift+Enter adds a new line. Ignored while an IME is composing a word. */
  function onComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) return
    event.preventDefault()
    event.currentTarget.form?.requestSubmit()
  }

  /** Dispatch a chat action; a restart also forgets what was saved for the old draft. */
  function act(action: ChatAction) {
    if (action.type === 'restart') {
      draftGeneration.current += 1
      asked.current = null
      session.current = emptySession
      setServer(null)
    }
    dispatch(action)
  }

  const formTemplate =
    state.stage === 'form' ? context.templates.find((t) => t.key === state.draft.template_key) : undefined
  const draft = completedDraft(state)
  const review = reviewOf(state, context)

  async function start() {
    if (!review || state.stage !== 'draft_ready' || state.clarify.length > 0) return
    const local = { missing_fields: review.missing_fields, opening_line: null }
    if (reviewView(review.brief, local, server).missing_fields.length > 0) return
    const generation = draftGeneration.current
    setBusy(true)
    const out = await runStarter(starter, review.brief, session.current)
    if (out === null) return // a Start is already in flight; it clears `busy` itself
    setBusy(false)
    if (generation !== draftGeneration.current) return // the user restarted
    session.current = out.session
    const result = out.result
    if (result.server) setServer(result.server)
    switch (result.kind) {
      case 'started':
        dispatch({ type: 'start' })
        // Opens the call even if the user left this screen while it was being placed:
        // a call that is ringing should be on screen.
        onCallStarted?.(result.callId)
        break
      case 'saved_not_connected':
        dispatch({ type: 'saved_not_connected' })
        break
      case 'clarify':
        // The server saved the plan but has questions about how to read it. Nothing is dialed yet.
        dispatch({ type: 'clarify', questions: result.questions })
        break
      case 'profile_required':
        dispatch({ type: 'note', text: result.message })
        onProfileRequired?.()
        break
      case 'blocked':
      case 'error':
        dispatch({ type: 'note', text: result.message })
        break
    }
  }

  return (
    <section className="precall-chat" aria-label="Chat">
      <header className="precall-topbar">
        <div className="precall-title">
          <h1>Chat</h1>
          {modeNote && (
            <span className="precall-mode" title={modeNote.title}>
              {modeNote.text}
            </span>
          )}
        </div>
        <button type="button" className="precall-pill" onClick={() => act({ type: 'restart' })}>
          Restart
        </button>
      </header>

      <div className="precall-feed" role="log" aria-live="polite" aria-label="Conversation">
        <div className="precall-feed-in">
          {state.messages.map((m) => (
            <Fragment key={m.id}>
              <p className={`precall-msg ${m.from}`}>{m.text}</p>
              {/* The review card sits under "Here's the plan", and stays there after Start. */}
              {m.id === state.reviewAfterId && draft && review && (
                <ReviewCard
                  review={review}
                  draft={draft}
                  profile={context.profile}
                  started={state.stage === 'started'}
                  outcome={state.startOutcome}
                  server={server}
                  busy={busy}
                  waiting={state.clarify.length > 0}
                  onEdit={(target) => act({ type: 'edit', target })}
                  onStart={() => void start()}
                />
              )}
            </Fragment>
          ))}
          {formTemplate && (
            <div ref={formTop}>
              <TemplateForm
                key={state.nextId}
                template={formTemplate}
                profile={context.profile}
                draft={state.draft}
                error={state.formError}
                onSubmit={(form) => act({ type: 'submit_form', form })}
              />
            </div>
          )}
          <div ref={feedEnd} />
        </div>
      </div>

      {state.chips.length > 0 && (
        <div className="precall-chips" role="group" aria-label="Quick replies">
          {state.chips.map((chip) => (
            <button
              key={chip.label}
              type="button"
              className={`precall-chip${chip.quiet ? ' quiet' : ''}`}
              onClick={() => act(chip.action)}
            >
              {chip.label}
            </button>
          ))}
        </div>
      )}

      <form className="precall-composer-wrap" onSubmit={onSubmit}>
        <div className={`precall-composer${state.awaiting ? ' await' : ''}`}>
          <textarea
            ref={input}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={onComposerKeyDown}
            placeholder={state.placeholder}
            aria-label={state.placeholder}
            disabled={state.stage === 'form'}
            autoComplete="off"
            inputMode={state.awaiting === 'phone' ? 'tel' : 'text'}
          />
          <button type="submit" className="precall-send" aria-label="Send" disabled={text.trim() === ''}>
            ↑
          </button>
        </div>
      </form>
      {overlay}
    </section>
  )
}
