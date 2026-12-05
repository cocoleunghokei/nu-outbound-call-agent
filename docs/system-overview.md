# System overview

A map of the whole system for teammates who have not read the [blueprint](architecture.md). It answers three questions: what the system does, how one call flows through it, and where your code plugs in. Details live in the [blueprint](architecture.md) and the [During-call tech doc](tech-doc-during-call.md); this page links to them instead of repeating them.

![Outbound Call Agent: the architecture on one page](images/architecture-overview.png)

In one paragraph: the user (Alex) fills in a brief, the backend places a phone call through Vapi, and the AI agent talks to the business. When the agent is missing something it pauses, pings Alex for a one-tap reply (45 s), then continues the call. Alex can also type an instruction to the agent mid-call. After the call, the result page shows the outcome, what Alex asked for against what the business agreed, what was shared and the transcript.

Colours: **grey** = foundation, **blue** = Steve (onboarding), **green** = Lotto (pre-call), **orange** = Coco (during call), **purple** = Harper (post-call). Only three diagrams use colour: the big picture (section 1), the class diagram (section 2) and the webhook ingress flowchart (section 7). Wherever colour marks ownership, the owner's name is also in the node text. Owners are by area; since 2026-11-24 most changes in every area were made by Coco.

**Status (2026-12-05):** everything in the diagrams is built and deployed (Railway, Vercel, hosted Supabase), and the app places real calls, except what is drawn dashed: Web Push (the `notify` lane has no sender), the LLM call summary and email sign-in. Blue has no backend package of its own: onboarding and the profile run in the browser, writing `profiles` and `profile_fields` under row-level security. Current detail: [status.md](status.md).

Contents: [1. Big picture](#1-the-big-picture) · [2. Inside the backend](#2-inside-the-backend) · [3. The data](#3-the-data) · [4. One call](#4-one-call-start-to-finish) · [5. Pause and ping](#5-pause-and-ping-the-critical-path) · [6. States](#6-states) · [7. Webhook ingress](#7-webhook-ingress) · [8. Glossary](#8-glossary-and-further-reading) · [Try it locally](#try-it-locally)

## 1. The big picture

Look for: who talks to whom, and over which edge (dashed boxes are planned) (`E1` to `E12` are the edge numbers from [blueprint section 1](architecture.md#1-system-overview-and-communication-topology)).

```mermaid
flowchart LR
  classDef found fill:#eeeeee,stroke:#666666,color:#111111
  classDef steve fill:#dbeafe,stroke:#2563eb,color:#111111
  classDef planned fill:#dbeafe,stroke:#2563eb,color:#111111,stroke-dasharray:5 3
  classDef lotto fill:#dcfce7,stroke:#16a34a,color:#111111
  classDef coco fill:#ffedd5,stroke:#ea580c,color:#111111
  classDef harper fill:#f3e8ff,stroke:#9333ea,color:#111111

  subgraph Browser["Web app · React + Vite on Vercel · sidebar: Chat, Calls, Profile"]
    HOME["Chat home /<br/>onboarding form · template form · review · Start<br/>Lotto"]:::lotto
    PROFP["Profile /profile<br/>fields · Share freely / Ask me first<br/>Steve"]:::steve
    LIVE["Live call /live?call=id<br/>transcript · ping card · instruction · pause / resume / end<br/>Coco"]:::coco
    HIST["Calls /history<br/>sortable table · result page ?open=id<br/>Harper"]:::harper
  end

  subgraph Backend["Backend · FastAPI on Railway (one process)"]
    API["API routers<br/>/me · /briefs · /calls · /webhooks/vapi"]:::found
    ING["Webhook ingress<br/>auth · bind · redact · dedup · injection log"]:::found
    REG["Registries<br/>routers · tools · events · startup · workers · shutdown"]:::found
    EVT["Event log<br/>append_event"]:::found
    LCK["calls_lock<br/>lock_call · end_call_transition"]:::found
    VP["Voice port<br/>VapiVoice · FakeVoicePlatform · prompt_safety"]:::found
    BRF["Lotto: app/briefs<br/>builder · rules · interpret"]:::lotto
    CALLS["Coco: app/calls<br/>create · ask · gates · reply · commands<br/>outbox worker · sweeper · stall net · reconciler"]:::coco
    POST["Harper: app/postcall<br/>handlers · jobs worker · result_items · history API"]:::harper
    NOTIF["Steve (not built)<br/>Web Push sender for the notify lane"]:::planned
  end

  subgraph Supabase
    AUTH["Auth<br/>anonymous sessions · JWT / JWKS"]
    PG[("Postgres + RLS")]
    RT["Realtime<br/>call_events inserts"]
  end

  VAPI["Vapi<br/>voice Clara · tools · endCall"]
  DS["DeepSeek<br/>deepseek-flash"]
  DG["Deepgram nova-3"]
  TW["Twilio +1 231-359-4180<br/>phone network → business"]

  Browser -- "E1 REST + JWT + Idempotency-Key" --> API
  Browser -- "E2 sign in anonymously" --> AUTH
  Browser -- "profiles · profile_fields (RLS)" --> PG
  RT -- "E3 WSS (RLS)" --> LIVE
  API -- "JWKS" --> AUTH
  API --> BRF & CALLS & POST
  REG -. "register()" .- BRF & CALLS & POST
  CALLS -- "E6 create call · E8 control URL" --> VP --> VAPI
  VAPI -- "E7 webhooks" --> ING
  ING --> EVT --> PG
  ING -- "raw log · receipts · scores" --> PG
  ING -- "tool and event handlers" --> CALLS & POST
  CALLS & POST --> LCK --> PG
  PG -- "E3b" --> RT
  VAPI -- "model" --> DS
  VAPI -- "speech to text" --> DG
  VAPI -- E10 --> TW
  BRF -- "E12 custom goals" --> DS
  NOTIF -. "E5 Web Push (not built)" .-> LIVE
```

Off the call path, GitHub Pages hosts the in-call eval history page and the demo deck ([devops.md](devops.md#github-pages)).

**Your part:** the ownership map from [`backend/README.md`](../backend/README.md#ownership-map), with the requirement IDs ([requirements.md](requirements.md)).

| Owner | Package | Requirements | Builds on |
| --- | --- | --- | --- |
| Steve | Frontend `src/lib/` (session, profile), `precall/OnboardingStep.tsx`, `src/profile/`; the destination allowlist and deploy. No backend package: `app/profile/` and `app/notifier/` were never built. | ON-1 to ON-8, Web Push | `profiles`, `profile_fields` (written by the browser under RLS), `push_subscriptions` and the outbox `notify` lane (unused) |
| Lotto | `app/briefs/` (templates, builder, rules, interpret, rate limit) | PC-1 to PC-7 | `briefs`, `brief_builds`, the `create-call` contract |
| Coco | `app/calls/` (`POST /calls`, ask manager, gates and scoring, status machine, commands including DC-10, outbox worker, sweeper, stall net, reconciler) | DC-* | voice port, `call_secrets`, `pings`, outbox `control` lane, the `ask_user`, `report_decision`, `status-update` and `speech-update` handlers |
| Harper | `app/postcall/` (handlers, jobs, `result_items`, history API) | PO-1 to PO-6 | the `report_outcome` and `end-of-call-report` handlers, `shared_fields`, outbox `jobs` lane |

The frontend is split by the same lines: `src/precall/` (Lotto), `src/profile/` and `src/lib/` (Steve), `src/live-call/` (Coco), `src/history/`, `src/result/` and `src/postcall/` (Harper), with the sidebar in `src/shell/`.

## 2. Inside the backend

Look for: the interfaces each owner codes against. Foundation code is built; owners call it and register into it.

```mermaid
classDiagram
  class Registries {
    +add_router(router)
    +on_startup(fn(ctx))
    +add_worker(fn(ctx))
    +on_shutdown(fn(ctx))
    +tools: ToolRegistry
    +events: EventRegistry
  }
  class AppContext {
    <<frozen>>
    +pool: AsyncConnectionPool?
    +settings: Settings
    +registries: Registries
  }
  class ToolRegistry {
    +register_tool_handler(name, fn)
    +get(name) ToolHandler?
    +names() list
  }
  class EventRegistry {
    +register_event_handler(vapi_type, fn)
    +get(vapi_type) EventHandler?
  }
  class ToolCallContext {
    +call_id: UUID
    +user_id: UUID
    +tool_call_id: str
    +name: str
    +arguments: dict
    +source_ts: datetime?
    +dimensions: dict? (read-only, gates)
    +confidence: str? (read-only, gates)
  }
  class WebhookIngress {
    <<module app/webhooks/vapi.py>>
    +dispatch_pending(pool, limit=50, *, tools) int
    +run_ingress_startup(pool, tools)
  }
  class WebhookNormalise {
    <<module app/webhooks/normalise.py>>
    +split_units(redacted_body) list
    +normalise_unit(unit, secrets)
  }
  class VoicePlatform {
    <<Protocol>>
    +create_call(assistant, customer_e164, metadata, snapshot) CreatedCall
    +get_call(vapi_call_id) dict
    +send_control(control_url, message)
    +find_call_by_app_id(call_id, created_after) CreatedCall?
  }
  class VapiVoice
  class FakeVoicePlatform
  class CreatedCall {
    +vapi_call_id: str
    +control_url: str?
    +listen_url: str?
  }
  class VoicePort {
    <<module app/voice/port.py>>
    +prepare_assistant(assistant, snapshot) dict
  }
  class PromptSafety {
    <<module app/voice/prompt_safety.py>>
    +resolve_task_vars(brief, snapshot) dict
    +assert_prompt_safe(text, snapshot)
    +build_first_message(brief, snapshot) str
  }
  class Snapshot {
    +fields: key to value and sharing
    +get(key)
  }
  class CallsLock {
    <<module app/calls_lock.py>>
    +lock_call(conn, call_id) CallRow
    +write_call_secrets(conn, call_id, control_url, listen_url) bool
    +end_call_transition(conn, call_id, reason, source) bool
  }
  class EventLog {
    <<module app/events.py>>
    +append_event(conn, call_id, type, source, payload, occurred_at, dedup_key) CallEvent?
  }
  class SecretRegistry {
    +add(value)
    +all() frozenset
    +add_settings(settings)
    +load_call_secrets(conn) int
  }
  class RedactingFormatter
  class CocoHandlers:::coco {
    <<app/calls, Coco>>
    ask_user and report_decision tool handlers
    status-update and speech-update event handlers
  }
  class HarperHandlers:::harper {
    <<app/postcall, Harper>>
    report_outcome tool handler
    end-of-call-report event handler
  }
  class Gates:::coco {
    <<module app/calls/gates.py + scoring.py, Coco>>
    money · low offer · needless ping or counter
    missing detail · new proposal · never-agree
    named fallback · give-up · unsaid name · report day
  }
  classDef coco fill:#ffedd5,stroke:#ea580c,color:#111111
  classDef harper fill:#f3e8ff,stroke:#9333ea,color:#111111
  VoicePlatform <|.. VapiVoice
  VoicePlatform <|.. FakeVoicePlatform
  VoicePlatform ..> CreatedCall
  VoicePlatform ..> VoicePort : create_call runs prepare_assistant
  VoicePort ..> PromptSafety : assert_prompt_safe
  PromptSafety ..> Snapshot
  Registries *-- ToolRegistry
  Registries *-- EventRegistry
  Registries ..> AppContext : hooks and workers receive
  ToolRegistry ..> ToolCallContext
  WebhookIngress ..> ToolRegistry : dispatch_pending(tools=reg.tools)
  WebhookIngress ..> WebhookNormalise
  WebhookIngress ..> CallsLock
  WebhookIngress ..> EventLog
  CallsLock ..> SecretRegistry
  CallsLock ..> EventLog
  RedactingFormatter ..> SecretRegistry
  CocoHandlers ..> ToolRegistry : register(reg)
  CocoHandlers ..> EventRegistry : register(reg)
  HarperHandlers ..> ToolRegistry : register(reg)
  HarperHandlers ..> EventRegistry : register(reg)
  CocoHandlers ..> Gates : refuse before writing
  HarperHandlers ..> Gates : report_outcome gates
```

**Your part:** Coco codes against `VoicePlatform`, `CallsLock` and the `ask_user` / `report_decision` / `status-update` / `speech-update` handlers. Harper codes against `report_outcome` and `end-of-call-report`. Steve and Lotto mostly add routers through `Registries.add_router`. Every owner package exposes `register(reg)`, which `create_app` finds automatically. `register` runs before the pool exists; loops (Coco's sweeper and control-lane outbox worker, Harper's jobs worker) go in `add_worker`, and each hook or worker gets an `AppContext` with the pool, settings and registries. Startup order: pool opens, startup hooks (the built-in `dispatch_pending` first, then `redact_llm_key` from briefs and `recover_outbox` from calls), workers start. A handler that refuses an action through a gate returns the refusal as its tool result; that counts as handled, and the agent corrects itself. Shutdown order: workers cancelled and awaited, shutdown hooks, pool closes.

The four rules every owner follows:

- Lock the call first (`lock_call` before any ping or outbox write).
- Write events only through `append_event`.
- Never send a profile value without going through the snapshot.
- Change contracts additively, then run `make -C contracts gen`.

## 3. The data

Look for: tables, keys, and who can read each one. Legend: a lock marks backend-only tables (the browser has no access). Every other table is readable by its owner through RLS (row-level security). Only the backend writes billing and audit data.

```mermaid
erDiagram
  profiles ||--o{ profile_fields : has
  profiles ||--o{ briefs : writes
  profiles ||--o{ push_subscriptions : "has (unused)"
  profiles ||--o{ brief_builds : "🔒 rate limit"
  briefs ||--o{ calls : starts
  calls ||--o{ call_events : "seq 1..n"
  calls ||--o{ pings : "≤1 open"
  calls ||--o{ tool_calls : "🔒 receipts"
  calls ||--o{ agent_scores : "🔒 scores"
  calls ||--o| call_secrets : "🔒 control URL"
  calls ||--o{ call_profile_snapshots : "🔒 values"
  calls ||--o{ shared_fields : "PO-3"
  calls ||--o{ outbox : "🔒 control·notify·jobs"
  calls ||--o{ vapi_raw_events : "🔒 redacted"
  calls ||--o{ call_events_failed : "🔒 dead letter"
  profile_fields {
    uuid user_id PK
    text key PK
    text value
    text sharing "share_freely | ask_first"
  }
  calls {
    uuid id PK
    uuid user_id FK
    uuid brief_id FK
    text status
    text outcome
    text vapi_call_id UK
    int last_seq
    timestamptz ended_at
    timestamptz paused_at "null unless paused"
    timestamptz create_attempted_at "crash-safety marker"
    int max_duration_s "900"
  }
  call_events {
    uuid event_id PK
    uuid call_id FK
    int seq "unique per call"
    text type
    text dedup_key "unique per call"
    jsonb payload
  }
  pings {
    uuid ping_id PK
    uuid call_id FK
    text kind "decision | field_approval"
    text state
    text question
    jsonb suggested_replies
    int remaining_ms "kept while paused"
    timestamptz expires_at "null while paused"
  }
  tool_calls {
    uuid call_id PK
    text tool_call_id PK
    text name
    jsonb arguments "keeps confidence/dimensions only while pending"
    text state "pending | handled | failed"
  }
  agent_scores {
    uuid call_id PK
    text tool_call_id PK
    text tool
    text confidence "high | medium | low"
    jsonb dimensions
  }
```

Notes:

- `idempotency_keys` (backend-only) is keyed by user, not call, so the diagram leaves it out.
- `confidence` and `dimensions` live in `agent_scores`. They also appear in the redacted `vapi_raw_events` delivery log, and in `tool_calls.arguments` while the receipt is `pending`. They are stripped from the receipt once it is `handled` or `failed`. Handlers get them only as read-only copies for the gates, and must not store them.
- Browser-readable: `profiles`, `profile_fields`, `briefs`, `push_subscriptions` (select and delete), `calls`, `call_events`, `pings` and `shared_fields`. The browser also inserts and updates its own `profiles` and `profile_fields` rows. Everything else is backend-only.
- `tool_calls` is backend-only, but the `result_items` from a `report_outcome` receipt reach the browser, checked, through `GET /calls/{id}/result` ([call-result-items.md](call-result-items.md)).
- Realtime publishes `call_events` and `pings`; the app subscribes to `call_events` only (pings arrive as `ping.opened` / `ping.resolved` events).
- The schema lives only in `supabase/migrations/`.

**Your part:** Steve builds on `profiles` and `profile_fields` (`push_subscriptions` is unused); Lotto on `briefs` and `brief_builds`; Coco on `pings` and the status in `calls`; Harper on `shared_fields` and `calls.outcome` (as in the ownership map above). A `profiles` row is created by the browser's onboarding upsert, or by the backend on its first write for that user. The foundation owns `call_events`, `tool_calls`, `agent_scores`, `call_secrets`, `call_profile_snapshots`, `outbox`, `vapi_raw_events` and `call_events_failed`.

### Data flow

Look for: where each piece of data comes from, which table holds it, and who reads it. Rounded boxes are processes, cylinders are tables, plain boxes are outside parties. Every write by the backend happens under `lock_call` in one transaction (section 2).

```mermaid
flowchart LR
  U["User's browser"]
  V["Vapi (live call)"]
  DS["DeepSeek API"]

  P1("Onboarding and profile<br/>browser, RLS")
  P2("Brief builder<br/>app/briefs")
  P3("Call creation<br/>POST /calls")
  P4("Webhook ingress<br/>app/webhooks")
  P5("Tool and event handlers<br/>ask, decisions, gates, outcome")
  P6("Replies and commands<br/>reply, pause, resume, end, instruction")
  P7("Control worker<br/>outbox control lane")
  P8("Post-call jobs<br/>outcome, shared fields")
  P9("History and result API<br/>GET /calls, /result")
  RT("Supabase Realtime")

  PF[("profiles, profile_fields")]
  BR[("briefs")]
  BB[("brief_builds")]
  CA[("calls")]
  SN[("call_profile_snapshots")]
  SE[("call_secrets")]
  CE[("call_events")]
  PI[("pings")]
  TC[("tool_calls, agent_scores")]
  OB[("outbox")]
  SF[("shared_fields")]
  RAW[("vapi_raw_events")]

  U -- "name, calling name, phone, email, sharing" --> P1 --> PF
  U -- "goal, business, number, must-haves, backups" --> P2
  PF -- "which fields are filled" --> P2
  P2 -- "custom goal" --> DS -- "summary, ideas" --> P2
  P2 --> BR
  P2 -- "rate limit row" --> BB
  U -- "brief_id" --> P3
  BR & PF --> P3
  P3 -- "call row 'creating'" --> CA
  P3 -- "copy of values and sharing" --> SN
  SN -- "share-freely values only" --> P3
  P3 -- "inline assistant config" --> V
  V -- "call id, control and listen URLs" --> P3 --> SE
  V -- "webhooks: status, transcript, tool calls, end report" --> P4
  P4 -- "redacted body" --> RAW
  P4 -- "final transcript lines" --> CE
  P4 -- "receipt, scores" --> TC
  P4 --> P5
  P5 -- "status" --> CA
  P5 -- "question, 45 s clock" --> PI
  P5 -- "ping.opened, agent.decision" --> CE
  P5 -- "fillers" --> OB
  CE -- "new rows" --> RT -- "live transcript, ping card, status" --> U
  U -- "answer, pause, resume, end, instruction" --> P6
  P6 -- "answered or expired" --> PI
  P6 -- "command.applied" --> CE
  P6 -- "control rows" --> OB
  SN -- "approved ask-first value" --> P6
  OB --> P7
  SE --> P7
  P7 -- "say, add-message, mute, end-call" --> V
  P4 -- "end-of-call report" --> P8
  TC -- "report_outcome" --> P8
  P8 -- "outcome, ended" --> CA
  P8 -- "what was spoken" --> SF
  P8 -- "call.ended" --> CE
  U -- "open a call" --> P9
  CA & BR & TC & CE & SF --> P9
  P9 -- "outcome, asked vs got, agreed, shared, transcript" --> U
```

Three rules show in it. Ask-first values reach the call only through an approved ping, never through the assistant config. Only the backend writes `calls`, `call_events` and `pings`; the browser writes only its own profile and reads the rest through RLS. The control and listen URLs go straight from Vapi into `call_secrets` and never reach the browser.

## 4. One call, start to finish

Look for: what is committed before anything is sent, and where Realtime takes over.

```mermaid
sequenceDiagram
  autonumber
  actor U as Alex (browser)
  participant SA as Supabase Auth
  participant B as Backend
  participant DB as Postgres
  participant RT as Realtime
  participant V as Vapi
  actor R as Receptionist
  U->>SA: sign in anonymously (first visit, no sign-in screen)
  U->>DB: onboarding form: upsert profiles + profile_fields (RLS)
  U->>B: POST /briefs/interpret (custom goal, DeepSeek), then POST /briefs + Idempotency-Key
  B-->>U: brief + missing_fields + questions the server can't settle
  Note over U: the chat asks those questions, then PATCH /briefs
  U->>B: POST /calls {brief_id} + JWT + Idempotency-Key
  B->>DB: one txn: claim key, lock and re-check brief, number, allowlist, readiness, then calls 'creating' + snapshot + create_attempted_at, COMMIT
  Note over B,DB: committed before Vapi is called (crash-safe)
  B->>V: create_call (prepare_assistant: no ask-first values, recording off)
  alt placed
    V-->>B: vapi_call_id + control URL
    B->>DB: lock_call, store vapi_call_id, write_call_secrets, 'dialing'
  else timeout or 5xx (VoiceUncertain)
    B->>DB: 'creation_uncertain' (reconciler: find_call_by_app_id, never resend)
  else 4xx or not sent
    B->>DB: 'failed'
  end
  B-->>U: 201 {call_id, status}, the browser opens /live?call=id
  V->>R: dials, then firstMessage "Hi, I'm an AI assistant calling on behalf of Alex. This call is transcribed. ..."
  loop each final line
    V->>B: webhook transcript
    B->>DB: append_event transcript.final
    DB-->>RT: new row
    RT-->>U: live transcript (target < 2 s)
  end
  opt Alex types an instruction (DC-10), or the agent needs Alex (section 5)
    U->>B: POST /calls/{id}/commands {instruction}
    B->>V: outbox worker: add-message with Alex's instruction
  end
  V->>B: tool-calls report_decision (accept, take_fallback, ...), checked by the gates
  V->>B: tool-calls report_outcome {outcome, details, result_items}, checked by the gates
  V->>V: endCall
  V->>B: webhook end-of-call-report
  B->>DB: end_call_transition (ended, delete secrets) + jobs: outcome, shared fields
  RT-->>U: call.ended: in-tab notification and "View call record"
  U->>B: GET /calls/{id}/result
  B-->>U: outcome · asked vs got (checked result_items) · agreed · shared · transcript
```

**Your part:** Steve owns the anonymous session and onboarding steps. Lotto owns the brief and its questions. Coco owns call creation, the reconciler, instructions and the gates. The foundation runs the transcript loop. Harper owns `report_outcome`, the end-of-call jobs and the result page. Web Push (a notification with the tab closed) is not built.

## 5. Pause and ping, the critical path

Look for: everything that happens inside one transaction before the 200, and the race between Alex's reply and the 45 s timeout (exactly one wins).

```mermaid
sequenceDiagram
  autonumber
  participant R as Receptionist
  participant V as Vapi agent
  participant B as Backend
  participant DB as Postgres
  actor U as Alex
  R->>V: "Thursday 4pm?"
  V->>R: "Let me check with Alex, one moment"
  V->>B: tool-calls ask_user {question, reason, suggested_replies, confidence, dimensions, offer?}
  B->>DB: one txn: lock_call → receipt → gates (needless ping) → ask_user handler (ping 'open' +45 s, ping.opened event, 'waiting_on_you', fillers) → agent_scores
  Note over B,DB: COMMIT, then ack
  B-->>V: 200, tool result "tell them you are checking, then wait"
  par ping to the user
    DB-->>U: Realtime ping.opened event, ping card
    Note over B,U: Web Push not built: a notify row is queued, nothing sends it
  and keep the line warm
    loop at 15 s and 30 s while open
      B->>V: say "Thanks for holding, I'm still checking with Alex."
    end
  end
  alt Alex replies in time
    U->>B: POST /calls/{call_id}/pings/{ping_id}/reply + JWT + Idempotency-Key
    B->>DB: one txn: lock_call → ping answered (wins race) + outbox control row, COMMIT
    B->>V: outbox worker sends add-message "Alex's answer to 'Thu 4pm?': ask for Fri (You are no longer waiting: act on this now.)"
  else 45 s pass
    B->>DB: one txn: lock_call → ping expired + outbox control row, COMMIT
    B->>V: outbox worker sends add-message "The user did not reply in time. Use a matching fallback or end politely."
  else the agent takes a better offer itself (report_decision accept or take_fallback, passes the gates)
    B->>DB: ping superseded, back to 'talking'
  end
  Note over V,B: stall net: if the agent says it is checking but never calls ask_user, the sweeper opens the question 5 s later
  V->>R: continues the call
```

**Your part:** Coco owns the ask manager, the reply and timeout race, the fillers and the stall net. Web Push (Steve) is not built. The foundation provides the receipt, the locking, the score storage and the registry. See [blueprint section 6](architecture.md#6-pause-and-ping-sequence-the-critical-path).

## 6. States

Look for: the only ways a call and a ping change state.

Call status (DC-14):

```mermaid
stateDiagram-v2
  [*] --> creating
  creating --> dialing
  creating --> creation_uncertain : timeout, 5xx, or stuck 15 s
  creation_uncertain --> dialing : found by app id
  creation_uncertain --> failed : not found by max duration + 5 min
  creating --> failed : 4xx or not sent
  creating --> talking : in-progress
  creation_uncertain --> talking : in-progress
  creating --> ended
  creation_uncertain --> ended : found already ended at Vapi
  dialing --> in_phone_menu
  in_phone_menu --> talking
  dialing --> talking
  talking --> waiting_on_you : ping open
  waiting_on_you --> talking : answered / expired / superseded
  talking --> on_hold : user pause
  in_phone_menu --> on_hold : user pause
  on_hold --> talking : resume, no open ping
  on_hold --> waiting_on_you : resume, ping open (timer restored)
  waiting_on_you --> on_hold : pause (timer frozen)
  dialing --> ended
  in_phone_menu --> ended
  talking --> ended
  waiting_on_you --> ended
  on_hold --> ended
  ended --> [*]
  failed --> [*]
  note right of ended : any non-terminal state → ended via end_call_transition
  note right of in_phone_menu : reserved, no code sets it yet (DC-2, P2)
```

**Your part:** Coco owns the state machine. `end_call_transition` is the only way into `ended`. Both `ended` and `failed` are terminal: it changes nothing for a call that is already in either, so a late `status-update` cannot revive a call.

Ping state:

```mermaid
stateDiagram-v2
  [*] --> open
  open --> answered : reply wins
  open --> expired : 45 s timeout wins
  open --> superseded : newer question, or the agent took a better offer
  open --> cancelled : call ended
  answered --> [*]
  expired --> [*]
  superseded --> [*]
  cancelled --> [*]
```

**Your part:** Coco owns ping transitions. A call has at most one `open` ping (a partial unique index enforces it). A `report_decision` with `accept` or `take_fallback` that is newer than the open `decision` ping closes it as `superseded` and returns the call to Talking (`app/calls/decisions.py`). An Ask-me-first approval ping is never closed this way. A question that arrives later than the open one is stored `superseded` and never shown.

## 7. Webhook ingress

Look for: what has already happened by the time your handler runs. The code is `app/webhooks/vapi.py`; the order below matches it.

```mermaid
flowchart TD
  classDef coco fill:#ffedd5,stroke:#ea580c,color:#111111
  classDef harper fill:#f3e8ff,stroke:#9333ea,color:#111111

  A["POST /webhooks/vapi"] --> B{"secret ok?"}
  B -- no --> X["401, nothing written"]
  B -- yes --> C{"partial transcript?"}
  C -- yes --> Y["200, nothing stored"]
  C -- no --> D["bind call → lock_call → write_call_secrets (live calls only) → insert redacted raw"]
  D --> E{"bound?"}
  E -- no --> W["commit → 200, raw row only"]
  E -- yes --> F["split_units"]
  F --> G["per unit, own savepoint:<br/>normalise_unit (decode + validate)"]
  G -- invalid --> H["rollback unit · dead letter · continue"]
  G -- transcript --> T["append_event"] --> INJ["injection log: pattern names only (DC-13)"]
  T -- error --> H
  G -- "status-update, speech-update" --> OC["event handler<br/>Coco"]:::coco
  G -- "end-of-call-report" --> OH["event handler<br/>Harper"]:::harper
  G -- "other type" --> OX["no handler: raw row only"]
  OC -- error --> H
  OH -- error --> H
  G -- tool call --> R["lock_call → receipt (kept)"]
  R -- "duplicate" --> S["reuse stored result if handled, else 'received'"]
  R -- "new, no handler" --> P["stays pending · 'received'"]
  R -- new --> HS["nested savepoint: tool handler"]
  HS -- "ask_user, report_decision" --> HC["tool handler<br/>Coco<br/>may return a gate refusal"]:::coco
  HS -- "report_outcome" --> HP["tool handler<br/>Harper<br/>may return a gate refusal"]:::harper
  HC -- error --> HF["rollback handler only · receipt = failed · dead letter · 'received'"]
  HP -- error --> HF
  INJ & OC & OH & OX & S & P & HC & HP & HF & H --> K{"COMMIT ok?"}
  K -- yes --> I["200: results for tool-calls messages, {} for the rest"]
  K -- no --> Z
  D -- "DB down (pool, bind, lock, raw insert)" --> Z["503 db_unavailable"]
  G -- "DB down in a unit (OperationalError)" --> Z
```

Notes: a body that is not JSON, or has no `message`, is a 400 before anything else. A tool with no registered handler is stored `pending` and answered `"received"`; `dispatch_pending` runs it at startup and every 5 s from the sweeper. A gate refusal returned by a handler counts as handled: the receipt stores the refusal, and the agent gets it as the tool result. Unit errors are dead-lettered and the delivery is still acknowledged; only database failures give a 503 (`retryable`), so Vapi may retry. A transient database error inside a handler (`psycopg.OperationalError`, such as a lock timeout or deadlock) is a database failure too: the whole delivery rolls back, receipt included, and is retried.

Tool handlers run once: the receipt stops a redelivery from rerunning them. Event handlers (`status-update`, `speech-update`, `end-of-call-report`) have no receipt. They rerun on every redelivery, and one that raises is dead-lettered and never retried, so **event handlers must be idempotent**: pass a `dedup_key` to `append_event` (for example `status:<status>`) and use guarded UPDATEs (`... where state = 'open'`) so a second run changes nothing.

**Your part:** you write the coloured box labelled "event handler" or "tool handler" (Coco: `ask_user`, `report_decision`, `status-update`, `speech-update`; Harper: `report_outcome`, `end-of-call-report`). You run inside the transaction with the call lock held, so do not commit and do not call the network.

## 8. Glossary and further reading

- **Ping:** a question to the user mid-call (`pings` row), with a 45 s timer. At most one is open per call.
- **Brief:** the user's request for one call (who to call, what to do, must-haves, nice-to-haves, backups, never-agree items), written in the pre-call flow (`briefs`). The server adds structured `rules` to its items and asks the questions it can't settle before Start.
- **Snapshot:** the copy of the user's profile taken when a call starts (`call_profile_snapshots`). The call only ever sees the snapshot.
- **Ask-first:** a profile value the agent must not say until the user approves it in a ping. It never goes into the prompt. `share_freely` values may.
- **Outbox lane:** a queue inside the `outbox` table: `control` (commands to the live call), `notify` (pushes; nothing sends them yet) and `jobs` (post-call work).
- **Control URL:** the per-call Vapi URL used to send live commands. It is a secret: stored in `call_secrets`, deleted when the call ends, redacted from logs.
- **Receipt:** the `tool_calls` row written for each Vapi tool call before its handler runs. A redelivery reuses it and never reruns the handler. Event handlers have no receipt, so they must be idempotent.
- **Gate:** a check in `app/calls/gates.py` that refuses an agent action (an accept after money was mentioned, an unnamed fallback, a needless ping, …) and tells the agent what to do instead.
- **Instruction (DC-10):** text the user types to the agent during a call, sent as a system message through the control lane.
- **Stall net:** the sweeper's check that opens a question when the agent said it would check with the user but never called `ask_user` (`app/calls/stall.py`).
- **Reconciler:** settles calls whose start never got a clear answer by looking them up at Vapi (`app/calls/reconcile.py`). It never resends a create.
- **Result items:** the asked-vs-got rows the agent reports in `report_outcome`, checked against the transcript before the result page shows them ([call-result-items.md](call-result-items.md)).
- **Allowlist:** `CALL_DESTINATION_ALLOWLIST`, the only numbers the backend will dial while per-user caps don't exist.
- **Anonymous session:** the Supabase session each browser gets on first use; there is no sign-in screen.

Further reading:

- [Architecture blueprint](architecture.md): [components](architecture.md#1-system-overview-and-communication-topology), [contracts](architecture.md#3-interface-contracts-and-data-formats), [delivery and failure rules](architecture.md#4-message-delivery-idempotency-and-failure-semantics), [pause-and-ping](architecture.md#6-pause-and-ping-sequence-the-critical-path)
- [During-call tech doc](tech-doc-during-call.md), [call result items](call-result-items.md), [template format](template-format.md), [demo script](demo-script.md)
- Evals in `backend/evals/` (briefs, in-call, post-call) and the [demo deck](../slides/README.md)
- [Requirements and IDs](requirements.md) (`ON-`, `PC-`, `DC-`, `PO-`)
- [Backend README](../backend/README.md): patterns by example, lock order, ingress and registries
- [CONTRIBUTING.md](../CONTRIBUTING.md) and [devops.md](devops.md): workflow and CI

## Try it locally

The dev tools (a seeded fake user, a recorded Vapi conversation replayed into the webhook, and a Realtime check) are `make -C backend seed-dev`, `make -C backend replay FIXTURE=… CALL_ID=…` and `make -C backend realtime-smoke`. Setup and what each one proves are in [backend/README.md](../backend/README.md#run-it-locally).
