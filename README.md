# Schumble Hosting Demo

A minimal starter app for hosting on **Schumble Sites** (`<slug>.schumble.dev`). Click **Use this template** (recommended for a clean history or a private repo) or **Fork** to start your first project.

## What this demonstrates

This app uses only the Python 3.13 standard library — no dependencies to install, so container builds on `linux/arm64` finish in seconds — and exercises every part of the Schumble Sites hosting contract:

- **Single root `Dockerfile`** (`linux/arm64`-compatible `python:3.13-slim`, running as a non-root `USER`).
- **`0.0.0.0:$PORT` binding** (`PORT` is injected automatically from your configured container port, default `8080`).
- **Health checks** on `/` and `/health` (HTTP `200`).
- **Persistent storage in `/data`** — a click counter and notes list stored in `/data/app.db` (SQLite) that survive container restarts and redeploys. Everything outside `/data` is replaced on each deploy.
- **Runtime environment variables** — set `APP_TITLE` in Schumble Sites → Environment Variables to customize the page heading without rebuilding.

## Deploy to Schumble Sites

1. Click **Use this template** → **Create a new repository** (or **Fork**) on GitHub.
   - Want to test your subdomain right away without creating a repo yet? You can also enter `stefanschell/schumble-hosting-demo` directly as a public repo in `/sites/`.
2. Open **schumble.dev/sites/** and select your site.
3. Under **GitHub & Container Setup**:
   - Enter your repository (`<your-user>/<your-repo>`), branch `main`, port `8080`, and health path `/` (or `/health`).
   - If your repository is **private**, tick **Private repository**, copy the read-only SSH deploy key, and add it in your GitHub repo under **Settings → Deploy keys** (leave *Allow write access* unchecked).
   - Click **Save settings**.
4. Click **Deploy**. Once the build and health check finish, click **Open site ↗**.
5. Optional: under **Environment Variables**, add `APP_TITLE` = `My First Site` and click **Save & restart** to see runtime env vars in action.

## Run locally

### With Python 3

```bash
python3 app.py
# Open http://localhost:8080
```

When run outside a container without `/data`, the SQLite database is stored locally in `./data/app.db`.

Run the unit tests:

```bash
python3 -m unittest -v
```

### With Docker or Podman

```bash
docker build -t schumble-hosting-demo .
docker run --rm -p 8080:8080 -e APP_TITLE="Local Container" -v "$PWD/data:/data" schumble-hosting-demo
```

## Adapting to another stack

Schumble Sites can run any single-container HTTP or WebSocket app (Vite/React, Astro, Next.js, Node/Express, Flask/FastAPI/Django, Go, Rust, PHP, etc.) as long as your repository follows these rules:

- Put a single `Dockerfile` at the repository root using `linux/arm64`-compatible base images (standard `node`, `python`, `nginx`, `golang`, `php`, and `alpine` images are multi-arch).
- Listen on `0.0.0.0:$PORT` (default `8080`).
- Return HTTP `2xx`/`3xx` on your configured health path within 60 seconds of startup.
- Keep any files or databases that must survive redeploys under `/data`.
- Read secrets and config from runtime environment variables only — env vars are never passed as Docker `--build-arg`s (avoid build-time secrets such as `VITE_*` or `NEXT_PUBLIC_*`).
- Remember that `/data` and runtime environment variables live solely inside the hosting VM and are not backed up by schumble.
