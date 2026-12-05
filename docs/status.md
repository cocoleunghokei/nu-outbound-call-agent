# Project status

Snapshot of 2026-12-05 (`main` @ `e68b4df`). The demo deck is in [`slides/`](../slides/README.md); the call to run on stage is in [demo-script.md](demo-script.md).

**One line:** the app places real phone calls end to end. You set up a call in the chat, the agent calls from our number, pings you when it needs you, and the result page shows what you asked for against what you got. What isn't built: Web Push, the LLM call summary, and email sign-in.

Update this page when something below changes, and link the PR.

## What the live site does

Site: https://nu-outbound-call-agent-frontend.vercel.app. A sidebar moves between **Chat**, **Calls** and **Profile**. Routes:

- `/`: chat home. A template call fills one form; a custom call is a short chat. Both end on the review card, where the server's questions are asked before Start.
- `/live?call=<id>`: the live call (transcript, status, ping card, instruction box, Pause / Resume / End). Without `call`, it plays the scripted demo call.
- `/history`: the call history table. `/history?open=<id>` opens one call's result page.
- `/profile`: your profile and, per field, whether the agent may share it.

The screens use real data whenever `VITE_API_URL` is set; demo data remains only for `/live` without a call id and for a build with no API URL. The first call placed from the app was on 2026-11-18 ([`spikes/vapi/RESULTS.md`](../spikes/vapi/RESULTS.md)).

| # | Layer | State | Where | Tracked in |
|---|---|---|---|---|
| 1 | Routing | Done. Start opens `/live?call=<id>`. An ended live call shows **View call record**, which opens `/history?open=<id>`; history rows open the same page. | `frontend/src/router.ts`, `App.tsx`, `shell/`, `LiveCallDemo.tsx` | #62, #89, #90, #95 (#46 is still open on GitHub and can be closed) |
| 2 | Vercel build | Done. The real screens follow `VITE_API_URL`. `VITE_LIVE_CALL_SOURCE` and `VITE_HISTORY_SOURCE` are opt-outs, set only to force `fake`. | `live-call/backend.ts`, `postcall/api.ts`, `precall/mode.ts` | #83 |
| 3 | Sign-in | Done (interim). Every screen signs the browser in anonymously; there is no sign-in screen. The first visit collects name, calling name, phone and email (not verified). `/profile` edits them. Email sign-in (ON-1) is retired: hosted Supabase won't send the code without custom SMTP. | `lib/session.ts`, `lib/accessToken.ts`, `lib/profile.ts`, `precall/OnboardingStep.tsx`, `profile/` | #70, #74, #75, #84, #95 |
| 4 | Placing a call | Done. `POST /calls {brief_id}` re-checks the brief and the destination allowlist, saves the call and its profile snapshot in one transaction, then sends one Vapi create. A start whose outcome is unknown is settled by the reconciler. | `backend/app/calls/create.py`, `calls/reconcile.py` | #59, #71, #74 |
| 5 | Deploy | Done. FastAPI on Railway (`uv run --no-dev`, health check `/health`), frontend on Vercel, hosted Supabase. | `backend/railway.toml`, [devops.md](devops.md) | #77, #81, #82 |

## What's built

**Platform (grey):**
- Supabase schema: 7 migrations, RLS on every table.
- FastAPI app with the registries, auth (JWKS, anonymous sessions allowed), idempotency and the error shape.
- Webhook ingress with secret check, normalising, redaction and a prompt-injection log (DC-13).
- Event log (`events.py`), outbox, sweeper and reconciler.
- JSON Schema contracts with generated Python and TS types.
- CI in `.github/workflows/`. Evals for briefs, the in-call agent and post-call results in `backend/evals/` (not in CI); the in-call eval history is published to GitHub Pages.

**Telephony:**
- Twilio number +1 231-359-4180, imported into Vapi. KYC approved 2026-11-10.
- The in-call agent runs on DeepSeek `deepseek-flash` through Vapi, with Deepgram nova-3 and the Vapi voice "Clara". The DeepSeek key is a Vapi credential.
- `spikes/vapi/RESULTS.md` records the first two calls from the app. The probe-kit verdicts and the go/no-go line are still blank.

**Requirements:**

| Area (owner) | Built | Missing |
|---|---|---|
| Onboarding (Steve) | JWT/JWKS auth with anonymous sessions (`backend/app/auth.py`), `GET /me`. Anonymous sign-in on every screen (`frontend/src/lib/`). First-visit profile form (ON-2, ON-3, ON-8). Profile page with Share freely / Ask me first per field (ON-5, ON-7; #95, #134). The browser writes `profiles` and `profile_fields` under RLS. Destination allowlist on the backend. | Email sign-in (ON-1, retired). Notification permission and test ping (ON-6). Web Push sender for the `notify` lane. |
| Pre-call (Lotto) | Chat home with a template form (#91), day and time validation (#111), must-have and nice-to-have ideas (#119), Restart (#98). `/briefs` API: create, get, patch, templates, build, interpret (DeepSeek `deepseek-flash`, 10 per hour). Rules read from brief items, and the questions the server can't settle are asked before Start (#107, #109). | #47 ("none"/"yes" saved as limits) and #48 (partly covered by #111). The chat still uses a copy of the templates (`precall/fakeBriefs.ts`) and builds briefs locally instead of calling `GET /briefs/templates` and `POST /briefs/build`. |
| During call (Coco) | `POST /calls` with the reconciler (#59). `ask_user` ping and reply racing a 45 s timeout; still-checking lines at 15 s and 30 s. Pause, Resume, End and the 2 min pause cap. Typed instruction to the agent (DC-10, #96). An answer or instruction ends the wait (#137). Stall net when the agent says it will check but never asks (#131). Code gates and Python offer scoring (#76, #94, #108). Prompt hardening and the in-call eval (#66, #69, #106, #113, #122). | Web Push for pings (DC-8). Phone-menu state (DC-2, P2). Live takeover (DC-12). Probe-kit verdicts. |
| Post-call (Harper) | `report_outcome` (with gates) and the end-of-call handler; the jobs worker for outcome (PO-1) and spoken fields (PO-3). `GET /calls` and `GET /calls/{id}/result`. Asked-vs-got rows (`result_items`) checked against the transcript (#110, #124 to #132). Sortable history table (#93). Full-width result page whose rows open the transcript (#100, #128, #138). In-tab call-ended notification (#54). Post-call evals. | LLM call summary (PO-2). Call-ended notification with the tab closed (PO-5). |

**Tests on `main`** (run 2026-12-05):
- Backend: 1,292 pass without the database (`make -C backend test`). The 226 database tests run in CI.
- Frontend: 584 pass (`make -C frontend test`).

## Open work

**Issues:**

| Issue | Owner | Note |
|---|---|---|
| #46 connect the screens | Coco, Lotto, Harper | Built (#62, #89, #90). Can be closed. |
| #47 typed "none"/"yes" saved as hard limits | Lotto | Open |
| #48 party size, day, time not validated | Lotto | Partly fixed by #111 (day and time pickers) and the party-size stepper |

**Open PRs:** only Dependabot's weekly bumps (#142, #143).

**Known infra issue:** the Vercel check fails on PRs from authors who aren't on the Vercel team ("Git author … must have access to the project"). It doesn't block merging, but those PRs get no preview deploy.

## Project structure

```
backend/                 FastAPI app (Python 3.12, uv), on Railway (railway.toml). See backend/README.md
  app/main.py            App factory; finds each package's register(reg)
  app/auth.py            Supabase JWT check (JWKS + legacy HS256); anonymous sessions allowed
  app/briefs/            Pre-call: templates, builder, rules, DeepSeek interpret, rate limit, /briefs  (Lotto)
  app/calls/             During call: POST /calls, ask_user, gates + scoring, pings, reply, commands
                         (pause/resume/end/instruction), outbox worker, sweeper, stall net,
                         reconciler, status, decisions, prompt + assistant config           (Coco)
  app/postcall/          Post-call: report_outcome, end-of-call report, jobs, result_items,
                         GET /calls and /calls/{id}/result                                   (Harper)
  app/voice/             Voice port, Vapi adapter, fake adapter, tool schemas, prompt safety
  app/webhooks/          POST /webhooks/vapi: verify, bind, redact, normalise, dispatch, injection log
  app/events.py          The only writer of public.call_events
  app/routers/me.py      GET /me                                                             (Steve)
  app/dev/               Local stack, seed and replay tools
  evals/                 briefs, incall (history page on GitHub Pages), postcall; not in CI
  tests/                 pytest; `-m db` tests need local Supabase (Docker)
frontend/                React 19 + TypeScript + Vite, on Vercel. See frontend/README.md
  src/App.tsx            Route -> screen inside the sidebar shell (router: src/router.ts)
  src/shell/             Sidebar: Chat, Calls, Profile
  src/precall/           Chat home, onboarding form, template form, review card, server questions, Start  (Lotto)
  src/profile/           Profile page and sharing settings                                   (Steve)
  src/live-call/         Live call page, ping card, instruction box, controls, mock + real data (Coco)
  src/history/           Call history table                                                  (Harper)
  src/result/            Call result page, asked-vs-got rows, transcript                     (Harper)
  src/postcall/          History and result API client, call-ended notification             (Harper)
  src/lib/               supabase.ts (the one client), session.ts, accessToken.ts, profile.ts
  src/contracts/         Generated TS types (don't edit; run make -C contracts gen)
contracts/               JSON Schemas for briefs, rules, events, pings, commands, tools, errors
supabase/migrations/     The schema (7 migrations; RLS on every table)
slides/                  Demo deck (built to GitHub Pages at /deck/)
spikes/vapi/             Vapi probe kit; RESULTS.md has the first calls from the app
docs/                    Requirements, system overview, architecture, tech doc, result items, demo script, this page
.github/workflows/       ci.yml, db-deploy.yml, pr-title.yml
```

Folder owners are the area owners; since 2026-11-24 most changes in every area were made by Coco.

## Configuration that decides demo vs real

| Variable | Where | Effect |
|---|---|---|
| `VITE_API_URL` | Vercel | Empty: the pre-call flow is demo, the live page plays the scripted call, history is fake. Set: all real. |
| `VITE_LIVE_CALL_SOURCE` | Vercel | Empty or `real`: the live page follows `?call=`. `fake`: always the scripted call. |
| `VITE_HISTORY_SOURCE` | Vercel | Empty or `real`: real calls. `fake`: fake calls. |
| `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` | Vercel | Needed to sign in. Anonymous sign-ins must be on in the Supabase project. |
| `CORS_ORIGINS`, `CORS_ORIGIN_REGEX` | Railway | The Vercel origin and its preview URLs. Without them the browser's calls are refused. |
| `VAPI_API_KEY`, `VAPI_PHONE_NUMBER_ID`, `VAPI_WEBHOOK_SECRET`, `PUBLIC_BASE_URL` (https), `VOICE_PLATFORM=vapi` | Railway | Without any of them `POST /calls` answers 503 `calls_not_configured`. |
| `CALL_DESTINATION_ALLOWLIST` | Railway | Set: only these numbers can be called; others get 422 `destination_not_allowed`. Empty: any valid US number. |
| `DEEPSEEK_API_KEY`, `DEEPSEEK_MODEL` (default `deepseek-flash`) | Railway | Without a key, custom goals use the user's own words. The in-call agent's DeepSeek key is separate: it lives in Vapi. |
| `DATABASE_URL`, `SUPABASE_URL` and the `SUPABASE_JWT_*` settings | Railway | Nothing can be stored or verified. |

Vite inlines `VITE_*` values at build time, so redeploy on Vercel after changing them. Variable names are in `frontend/.env.example` and `backend/.env.example`; values never go in git.
