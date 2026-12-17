# Developer guide

[简体中文](DEVELOPMENT.zh-CN.md)

## Local development

From the repository root, run `docker compose up --build --watch` in a terminal. Frontend source changes sync into Next.js. Backend changes trigger a rebuild. Keep the terminal open while developing. The frontend is at [port 5173](http://127.0.0.1:5173/), and the backend API explorer is at [port 8000](http://127.0.0.1:8000/docs). See the [README](../README.md) for first-time configuration.

For native development, use Python 3.12 and Node.js 22. Install backend dependencies in a virtual environment and use the existing frontend lockfile. Run the backend and frontend in separate terminals.

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

```bash
cd frontend
npm ci
npm run dev
```

## Code layout

The frontend keeps Next.js routes in `frontend/src/app`, shared helpers in `frontend/src/lib` and screens with their data helpers in `frontend/src/features/<area>` (`workspace`, `documents`, `billing`, `finance`, `assets`, `assistant`). Shared UI building blocks from [shadcn/ui](https://ui.shadcn.com/) live in `frontend/src/components/ui`; add more with `npx shadcn@latest add <name>` and keep each file within the size limits. `native-select.tsx` is our own small wrapper that styles a plain `<select>` like the other inputs; use it where a form needs native select behaviour. Colours are CSS variables in `frontend/src/style.css` (`primary`, `muted-foreground`, `border`, `chart-1` to `chart-5` and so on), so use classes such as `text-muted-foreground` and `bg-primary` instead of fixed hex values. Icons come from `lucide-react`. Import across folders with the `@/` alias, for example `@/lib/routes`, and use `./` within a folder. The backend groups code by area under `backend/app`: `assistant` (tool-calling chat), `billing`, `customers`, `documents`, `finance` (expenses, summaries, accounts and net worth), `ingestion`, `jobs` (form autofill), `rag`, `retrieval` and `providers`, with HTTP routes in `api` and shared infrastructure in `core`. `backend/evals` holds offline model evaluations, which are not copied into the Docker image. See [Extraction evaluation](ai/EXTRACTION_EVALUATION.md) and [Assistant evaluation](ai/ASSISTANT_EVALUATION.md).

## Checks and delivery

From the backend directory, run `python -m ruff check .` and `python -m pytest -q`. From the frontend directory, run `npm run lint`, `npm run typecheck`, `npm test` and the production build with `npm run build`. Frontend tests live next to the code they test as `*.test.ts` or, for React components, `*.test.tsx`. They run with [Vitest](https://vitest.dev/) in a jsdom environment; component tests render with [Testing Library](https://testing-library.com/docs/react-testing-library/intro/) and query by role and visible text, as a user would. Install new frontend packages with npm 11 (`npx npm@11 install ...`): npm 10.9 fails on this dependency tree with `Cannot read properties of null (reading 'edgesOut')`, although its `npm ci` installs the resulting lockfile fine. Dependency versions are bounded: backend requirements allow minor and patch updates below the next major version, and the frontend uses caret ranges with `package-lock.json` as the exact lock. The backend uses `httpx2`, which Authlib and Starlette also use; do not add `httpx` back. For UI changes, open the normal application entry and exercise the changed workflow. Update the corresponding Chinese and English documentation in the same change.

From the repository root, `python3 scripts/check_code_size.py` checks the AGENTS.md limits of 200 lines per source file and 50 lines per Python function; ESLint enforces the same limits for frontend files and functions.

[GitHub Actions](../.github/workflows/ci.yml) runs these checks on pushes and pull requests, builds the Docker images, builds and smoke-tests the production frontend image, and audits the frontend runtime dependencies with `npm audit --omit=dev`. Backend auditing is not in CI yet because chromadb has open advisories without a fixed release. [Dependabot](../.github/dependabot.yml) opens weekly update pull requests for pip, npm, GitHub Actions and Docker base images. Separate delivery workflows publish and deploy the [frontend](deployment/AZURE_FRONTEND.md) and [backend](deployment/AZURE_BACKEND.md) on Azure; each runs the same verification as CI before it builds the release image. Tests use synthetic PDFs and mocked provider responses. Any claim about real-model accuracy needs a separate evaluation.

## End-to-end tests

[Playwright](https://playwright.dev/) tests in [`e2e/`](../e2e/tests) drive Chromium through the real frontend and backend. They run locally, not in CI. Docker must be running. The first time, install the dependencies and the browser:

```bash
cd e2e && npm install && npx playwright install chromium
```

Then run `npm test` in `e2e/`. Each run rebuilds and recreates a separate Docker stack (`myprivateai-e2e`, ports 5174 and 8001) with empty data in tmpfs, and removes it afterwards, so it never touches the app on 5173 or its data volume. The backend there talks to a [fake model](../e2e/fake_model/server.py) instead of OpenAI: it recognises the document-analysis prompts and returns the fictional statement in [`statement_data.py`](../e2e/fixtures/statement_data.py), so the tests make no paid requests and always see the same results. If you change that data, regenerate `statement.pdf` with `backend/.venv/bin/python e2e/fixtures/generate_statement.py`. Before the tests it requests each page they visit once, because the Next dev server compiles a page on its first request. A failed run keeps a screenshot and trace under `e2e/test-results`; open the report with `npx playwright show-report`. Set `E2E_KEEP_STACK=1` to leave the stack running at http://127.0.0.1:5174 for debugging, and remove it later with `npm run stack:down`.

The current test uploads the fictional statement in Documents and checks the analysis preview, then opens Spending → Credit cards and checks the summary, category totals and transactions.

In Claude Code, a project Stop hook in [`.claude/settings.json`](../.claude/settings.json) runs [`scripts/e2e_stop_hook.py`](../scripts/e2e_stop_hook.py) whenever Claude finishes a turn. It fingerprints the files under `frontend/`, `backend/` and `e2e/` (ignoring what `.gitignore` ignores) and runs `npm test` only when they differ from the last passing run, which it records in `.git/e2e-stop-hook.json`. A failure blocks the stop and gives Claude the test output to fix; if Claude stops again without changing the code, the hook does not rerun. It skips the run, with a notice, when Docker is not running or `e2e/node_modules` is missing. Delete the state file to force a rerun.

## Schema migrations

Numbered migrations in [`backend/app/core/migrations`](../backend/app/core/migrations/__init__.py) create and change tables in both SQLite and PostgreSQL. The first database access in each process runs the pending ones in one transaction and records each in the `schema_migrations` table. PostgreSQL also takes an advisory lock so that concurrent Azure revisions do not run them twice. Version 1 (`v0001_baseline.py`) contains the schema from before versioning and also upgrades databases from earlier releases. If the database records a version newer than the code knows, database access fails with an error asking for a newer release.

To change the schema, add `vNNNN_<name>.py` with an `upgrade(connection)` function, append it to `MIGRATIONS` with the next version number, and add a test. Write SQL that works on both databases or branch on `connection.postgres`. Never edit a released migration, since databases that have already run it will not run it again.

## Troubleshooting

- **Browser still shows the previous version.** Building an image leaves the running container in place until Compose applies it. Run `docker compose up -d --build` or start Compose in Watch mode. Refresh after both services are up.
- **Page loads but buttons and uploads do nothing.** The Next.js dev server only serves its live-reload connection to origins listed in `allowedDevOrigins` in `frontend/next.config.mjs`, and without that connection the page never becomes interactive. The config allows `127.0.0.1` and `localhost`. If you open the dev server through another host name, add it there and restart the frontend.
- **Analysis fails after upload.** The PDF remains in Documents. Check the on-screen error, then use **Analyse** after fixing the provider or extraction issue. A saved document does not need to be uploaded again.
- **Backend logs.** Use `docker compose logs -f backend`. Application JSON logs use UTC by default. Set `MYPRIVATEAI_LOG_TIMEZONE` to an IANA zone such as `Australia/Sydney` for local timestamps with their offset; an unknown zone falls back to UTC. They omit request bodies, filenames and document contents. If the vector index cannot open, Documents still lists saved files and their last index status.
- **Stored data.** Docker uses the `myprivateai_data` volume. Stopping or recreating containers retains the volume. See the [architecture](ARCHITECTURE.md) for the storage paths.

## Move Docker data to a Mac folder

The default named volume survives container deletion and recreation. To browse or back up the data directly from macOS, use the [host directory override](../docker-compose.local-data.yml) to mount `~/.myprivateai-docker` at `/data`. From the repository root, copy the **entire** data directory together, including PDFs, SQLite, any legacy statement JSON and indexes.

```bash
data_dir="$HOME/.myprivateai-docker"
mkdir -m 700 "$data_dir" &&
  docker compose stop backend &&
  docker compose cp backend:/data/. "$data_dir/" &&
  test -s "$data_dir/myprivateai.sqlite3"
```

If the directory already exists, check its contents first. If the copy fails, restore the original service with `docker compose start backend`. Once the copy and database check succeed, use the host directory override:

```bash
export MYPRIVATEAI_HOST_UID="$(id -u)" MYPRIVATEAI_HOST_GID="$(id -g)"
docker compose -f docker-compose.yml -f docker-compose.local-data.yml run --rm --no-deps backend \
  sh -c 'test -w /data && test -w /data/myprivateai.sqlite3' &&
docker compose -f docker-compose.yml -f docker-compose.local-data.yml up -d --build
```

Reload Documents and Spending → Credit cards and check your records. The original named volume remains available. When recreating containers, use the same Compose file combination and host directory. For live development, use the same two `-f` arguments with `up --build --watch`. [Docker copy documentation](https://docs.docker.com/reference/cli/docker/container/cp/)
