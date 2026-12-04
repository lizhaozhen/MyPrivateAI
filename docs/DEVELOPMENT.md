# Developer guide

[简体中文](DEVELOPMENT.zh-CN.md)

## Local development

From the repository root, run `docker compose up --build --watch` in a terminal. Frontend source changes sync into Vite. Backend changes trigger a rebuild. Keep the terminal open while developing. The frontend is at [port 5173](http://127.0.0.1:5173/), and the backend API explorer is at [port 8000](http://127.0.0.1:8000/docs). See the [README](../README.md) for first-time configuration.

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

## Checks and delivery

Run backend tests with `python -m pytest -q` from the backend directory and the production build with `npm run build` from the frontend directory. For UI changes, open the normal application entry and exercise the changed workflow. Update the corresponding Chinese and English documentation in the same change.

[GitHub Actions](../.github/workflows/ci.yml) runs these checks and builds the Docker images on pushes and pull requests. Deployment and image publishing are pending. Tests use synthetic PDFs and mocked provider responses. Any claim about real-model accuracy needs a separate evaluation.

## Troubleshooting

- **Browser still shows the previous version.** Building an image leaves the running container in place until Compose applies it. Run `docker compose up -d --build` or start Compose in Watch mode. Refresh after both services are up.
- **Analysis fails after upload.** The PDF remains in Documents. Check the on-screen error, then use **Analyse** after fixing the provider or extraction issue. A saved document does not need to be uploaded again.
- **Backend logs.** Use `docker compose logs -f backend`. Application JSON logs use Australia/Hobart with a UTC offset. They omit request bodies, filenames and document contents. If the vector index cannot open, Documents still lists saved files and their last index status.
- **Stored data.** Docker uses the `myprivateai_data` volume. Stopping or recreating containers retains the volume. See the [architecture](ARCHITECTURE_FLOW.en.md) for the storage paths.
