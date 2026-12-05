# DevOps flow

How a change gets from a branch to the shared database and to production. The running pieces are Vercel (frontend), Railway (backend), hosted Supabase, Vapi with a Twilio number, and GitHub Pages for the eval history page and the demo deck.

## The flow

1. Branch off an up-to-date `main` (see [CONTRIBUTING.md](../CONTRIBUTING.md) for names).
2. Commit with Conventional Commits messages. The `commit-msg` hook rejects anything else.
3. Run `make check` (plus `make db-check` for database changes) and push.
4. Open a PR with a Conventional Commits title. CI runs automatically.
5. One teammate approves, all required checks are green, then **squash and merge**.
6. If the PR added migrations, the **Deploy database** workflow applies them to Supabase.

## Checks

| CI job | Local command | What it catches | Runs on |
| --- | --- | --- | --- |
| Hygiene and secret scan | `make hygiene secrets` | Leaked keys in the history of HEAD (main plus the PR), private keys, broken YAML/TOML/JSON, invalid workflows, merge markers, files over 1 MB, whitespace | Every PR and push to `main` |
| Lint, test, build | `make lint test build` | Each subproject's own checks, through its Makefile | Every PR and push to `main` |
| Database migrations | `make db-check` | Migrations that don't apply from scratch, schema lint errors, public tables without row-level security, plus the backend's database tests and the Realtime smoke check | PRs and pushes to `main` that touch `supabase/`, `backend/`, `contracts/`, the database scripts, `frontend/scripts/`, the frontend package files or `ci.yml` |
| PR title | none | PR titles not in Conventional Commits format | Every PR |

The git hooks installed by `make setup` run the hygiene checks on each commit, so most problems never reach CI.

## Plugging in the stack

Four subprojects have a `Makefile` with `lint`, `test` and `build`: `contracts/`, `backend/` (Python 3.12 + FastAPI, uv), `frontend/` (React + Vite, npm) and `spikes/vapi/`. The backend and frontend also have a toolchain setup in the `build` job of `.github/workflows/ci.yml` and an `.env.example`. If you add another subproject, repeat the same steps:

1. Add a `Makefile` in that folder with `lint`, `test` and `build` targets, and add the folder to `SUBPROJECTS` in the root `Makefile`. The root `make lint test build` and CI then run it.
2. Add the toolchain setup (for example `actions/setup-node` or `actions/setup-python` with dependency caching) to the `build` job in `.github/workflows/ci.yml`.
3. Add the language's formatter and linter to `.pre-commit-config.yaml`.
4. Add an `npm` or `uv` entry to `.github/dependabot.yml`.
5. Add `.env.example` with every variable name the app reads, and no values.
6. Update the stack table in `AGENTS.md`.

The `database` job also runs the backend's database tests and the Realtime smoke check (`make -C backend realtime-smoke`) against the local Supabase stack. If that step fails, the job prints the last 200 lines of the Realtime container log.

## Frontend deploys (Vercel)

Vercel's GitHub integration builds `frontend/`. Every merge to `main` goes to production, and every PR gets its own preview URL posted on the PR. The Vercel project is on the Hobby plan, so previews only build for commits by members of the Vercel team. For anyone else, Vercel posts a "not a member of this team" comment and skips the preview. CI still runs, so review those PRs from the diff or a local checkout. There's no workflow file for this; it's set up in the Vercel dashboard:

- Root directory: `frontend` (Vite is detected automatically)
- Environment variables, for Production and Preview: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` and `VITE_API_URL` (the Railway URL). Leave `VITE_LIVE_CALL_SOURCE` and `VITE_HISTORY_SOURCE` unset: the live and history screens use real data whenever `VITE_API_URL` is set, and either flag set to `fake` keeps the demo data. Vite inlines these at build time, so redeploy after changing them.
- `frontend/vercel.json` sends every path to `index.html`, so `/live`, `/history` and `/profile` survive a refresh or a shared link.
- The Supabase project needs anonymous sign-ins enabled (dashboard: Authentication, then Sign In / Providers): the app has no sign-in screen and signs each browser in anonymously. `supabase/config.toml` has the same switch for the local stack.
- No auth email is sent: the profile (name, calling name, phone, email) is collected on the first visit and the email is stored unverified (ON-3, ON-8). Anonymous sign-ins on is the only auth setting the hosted project needs; its email templates and SMTP don't matter. The email-code sign-in from #72/#73 was retired because hosted Supabase only lets projects with custom SMTP edit the templates that would carry the code; `supabase/templates/` and the `current_permanent_user` dependency are kept for when that returns.

## Backend deploys (Railway)

The backend is a Railway service built from `backend/`. Coco creates it. Like Vercel, there's no workflow file; it's set up in the Railway dashboard:

- Root directory: `backend`. The start command and health check are in `backend/railway.toml`. The start command runs `uv run --no-dev`, so the container installs only the runtime packages, never the dev group (pytest, ruff, mypy).
- Environment variables: every name in `backend/.env.example`. In production:
  - `DATABASE_URL`: the Supabase **session pooler** URI (port 5432). The direct host is IPv6 only and Railway can't reach it.
  - `SUPABASE_URL`, plus `SUPABASE_JWT_SECRET` only for legacy HS256 tokens (newer projects are verified through the JWKS).
  - `CORS_ORIGINS` with the Vercel production origin, and `CORS_ORIGIN_REGEX` for its preview URLs: `^https://nu-outbound-call-agent-fron[a-z0-9-]*\.vercel\.app$` (Vercel shortens the project name in preview hostnames).
  - `VOICE_PLATFORM=vapi`, `VAPI_API_KEY`, `VAPI_PHONE_NUMBER_ID`, `VAPI_WEBHOOK_SECRET`, and `PUBLIC_BASE_URL`, the service's own `https://` origin. If any is missing, `POST /calls` answers 503 `calls_not_configured`.
  - `CALL_DESTINATION_ALLOWLIST`: the test and demo phones in E.164, as a JSON list. Other numbers get 422 `destination_not_allowed`. Never commit the numbers.
  - `DEEPSEEK_API_KEY` for the custom-goal step; `DEEPSEEK_MODEL` defaults to `deepseek-flash`.
- Deploys follow `main`. Railway's "Deployment successful" only means the build and deploy steps finished, not that the app started; check the deploy log for `Uvicorn running` and `/health` for 200.

## Voice (Vapi and Twilio)

- The Twilio number +1 231-359-4180 is imported into Vapi as a phone number; its id is `VAPI_PHONE_NUMBER_ID`.
- Nothing needs setting in Vapi for webhooks: each call's assistant carries the server URL (`PUBLIC_BASE_URL` + `/webhooks/vapi`) and the `X-Vapi-Secret` header.
- Vapi has no DeepSeek keys of its own. Connect the team's DeepSeek key under Vapi **Integrations** (a `deep-seek` credential), or the agent has no model and the call fails with a DeepSeek 401. Update it there whenever the key is rotated.

## GitHub Pages

The `gh-pages` branch holds two generated pages. There is no workflow; both are pushed by hand, and both are public, so they must use fake data only.

- **In-call eval history:** `make -C backend eval-incall-publish` rebuilds it and commits it to `gh-pages` as `index.html`. Run it after judging an eval run.
- **Demo deck:** `python3 slides/build_page.py OUT.html`, then commit the file to `deck/index.html` on `gh-pages`. It is served at https://cocoleunghokei.github.io/nu-outbound-call-agent/deck/. See [slides/README.md](../slides/README.md).
- One-time setup (admin): Settings, then Pages, then Deploy from a branch, `gh-pages`, root.

## One-time repository setup (admin)

These settings live in GitHub, not in the repo, so a repo admin has to apply them.

**Branch protection for `main`** (Settings, then Branches, or Rules):

- Require a pull request before merging, with 1 approval.
- Require status checks to pass, and require branches to be up to date. Mark these as required: `Hygiene and secret scan`, `Lint, test, build`, `Database migrations`, `Conventional Commits title`. A skipped `Database migrations` job counts as passing.
- Block force pushes and deletions.

**Merge settings** (Settings, then General): allow squash merging only, with the PR title as the commit message, and auto-delete head branches.

**Database deploys** (Settings, then Environments): create an environment named `production`. Optionally add required reviewers so each migration deploy waits for approval. Then add these repository secrets:

| Secret | Where to get it |
| --- | --- |
| `SUPABASE_ACCESS_TOKEN` | Supabase dashboard, Account, Access Tokens |
| `SUPABASE_DB_PASSWORD` | The project's database password (ask Coco) |

The project ref defaults to the one in CONTRIBUTING.md. Set a `SUPABASE_PROJECT_REF` variable to override it. Until the secrets exist, the deploy job warns and skips, and migrations are pushed by hand with `supabase db push`.

## Maintenance

- Dependabot opens a weekly PR that bumps the pinned GitHub Actions, and one weekly PR with all minor and patch `uv` bumps for `backend/`.
- Dependabot also opens weekly PRs for `frontend/` npm packages: one for all minor and patch bumps, one for eslint majors, one for vite majors, and one per other major bump. TypeScript majors are ignored because `typescript-eslint` doesn't support TypeScript 7 yet; remove the `ignore` entry in `.github/dependabot.yml` once it does.
- When two Dependabot PRs touch `package.json`, the second one conflicts after the first merges. Comment `@dependabot rebase` on it. If someone has already pushed to that branch, Dependabot won't rebase it: merge `main` in by hand, regenerate `package-lock.json` with `npm install`, and run `make lint test build`.
- Run `pre-commit autoupdate` now and then to bump hook versions, and commit the result as `ci: update pre-commit hooks`.
