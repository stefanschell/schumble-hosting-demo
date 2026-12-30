# Schumble Hosting Demo

A minimal starter app for hosting on **Schumble Sites** (`<slug>.schumble.dev`). Click **Use this template** (recommended for a clean history or a private repo) or **Fork** to start your first project.

## What this demonstrates

This app uses only the Python 3.13 standard library — no dependencies to install, so container builds on `linux/arm64` finish in seconds — and exercises every part of the Schumble Sites hosting contract:

- **Single root `Dockerfile`** (`linux/arm64`-compatible `python:3.13-slim`, running as a non-root `USER`).
- **`0.0.0.0:$PORT` binding** (`PORT` is injected automatically from your configured container port, default `8080`) with graceful `SIGTERM` shutdown.
- **Health checks** on `/` and `/health` (HTTP `200`).
- **Persistent storage in `/data`** — a click counter and notes list stored in `/data/app.db` (SQLite in WAL mode with a busy timeout) that survive container restarts and redeploys. Everything outside `/data` is replaced on each deploy.
- **Runtime environment variables** — set `APP_TITLE` in Schumble Sites → **Environment** to customize the page heading without rebuilding.
- **Opt-in backups (`/usr/local/bin/schumble-backup`)** — `backup.py` is installed as `/usr/local/bin/schumble-backup` and streams a safe, read-only, gzipped SQLite snapshot to `stdout` so Schumble can pack it into its encrypted archives without exposing any public HTTP endpoint.

## Deploy to Schumble Sites

1. Click **Use this template** → **Create a new repository** (or **Fork**) on GitHub.
   - Want to test your subdomain right away without creating a repo yet? You can also enter `stefanschell/schumble-hosting-demo` directly as a public repo in `/sites/`.
2. Open **schumble.dev/sites/** and select your site.
3. Open the **Setup & Repo** tab:
   - Enter your repository (`<your-user>/<your-repo>`), branch `main`, port `8080`, and health path `/` (or `/health`).
   - If your repository is **private**, tick **Private repository**, copy the read-only SSH deploy key, and add it in your GitHub repo under **Settings → Deploy keys** (leave *Allow write access* unchecked).
   - Click **Save settings**.
4. Click **Deploy**. Once the build and health check finish, click **Open site ↗**.
5. Optional: open the **Environment** tab, add `APP_TITLE` = `My First Site`, and click **Save & restart** to see runtime env vars in action.
6. Optional: test opt-in backups (see [Backups](#backups) below).
7. Done trying the demo? Open **Maintenance → Reset site** to cleanly wipe the container, `/data`, env vars, saved backup file, and repo config before deploying your own repository (your subdomain and HTTPS certificate stay intact).

## Backups

Schumble Sites supports opt-in app backups up to **10 MiB** per site. When enabled, Schumble runs `/usr/local/bin/schumble-backup` directly inside the running container via rootless `podman exec` (no shell, `60s` timeout, no public HTTP endpoint), stores the latest opaque `.bin` blob on the Pi, and packs it under `sites/<slug>.bin` inside each encrypted Schumble backup archive. Restore is manual.

To try it with this demo:

1. Add a click or note on your live site so `/data/app.db` has data.
2. In `/sites/<slug>`, open **Maintenance → Backups** and click **Enable backups**.
3. Click **Back up now** and confirm the size and timestamp appear.
4. Click **Download latest** to save the `.bin` snapshot, then verify and inspect it locally:

```bash
gunzip -c <downloaded-file>.bin > test.db
sqlite3 test.db "SELECT * FROM counters; SELECT * FROM notes;"
```

## Run locally

### With Python 3.13

```bash
python3 app.py
# Open http://localhost:8080
```

When run outside a container without `/data`, the SQLite database is stored locally in `./data/app.db`.

Test the backup script locally against `./data/app.db` (requires Python 3.11+ for `sqlite3.Connection.serialize()`):

```bash
DATA_DIR=./data ./backup.py > backup.bin
gunzip -c backup.bin > test.db
sqlite3 test.db "SELECT * FROM counters; SELECT * FROM notes;"
```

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

- Put a single `Dockerfile` at the repository root (single container only, no `docker-compose`) using `linux/arm64`-compatible base images (standard `node`, `python`, `nginx`, `golang`, `php`, and `alpine` images are multi-arch).
- Listen on `0.0.0.0:$PORT` (default `8080`).
- Return HTTP `2xx`/`3xx` on your configured health path within 60 seconds of startup.
- Keep any files or databases that must survive redeploys under `/data` (mounted with Podman `:U` to match your container `USER`; everything outside `/data` is replaced on redeploy).
- Read secrets and config from runtime environment variables only — env vars are never passed as Docker `--build-arg`s (avoid build-time secrets such as `VITE_*` or `NEXT_PUBLIC_*`) and are never backed up by schumble.
- Containers run rootless with `NoNewPrivileges` and dropped Linux capabilities (prefer a non-root `USER`); HTTP allows up to `20 MB` bodies and a `60s` proxy/WebSocket read timeout (send heartbeats on idle WebSockets), with no LAN or SMTP-25 egress.
- Full `/data` directories are not backed up automatically. For essential state (up to `10 MiB`), include an executable `/usr/local/bin/schumble-backup` in your image that writes opaque backup bytes to `stdout` (empty output or non-zero exit is treated as a failure) and enable **Backups** under **Maintenance**.

## Working with AI

- **Copy-paste prompts:** On **Setup & Repo**, click **Copy setup prompt for AI** to give your coding agent the exact hosting contract for your subdomain (and **Copy error for AI** on any failed deploy in **Overview & Deploys**).
- **Schumble MCP:** Connect an AI client in **schumble Settings → AI connections** (`/schumble/ai-connections`) and enable your site to deploy, check updates, inspect build/runtime logs, and restart or roll back directly (repo URL, env secrets, backup toggle/downloads, and site reset stay web-UI-only).
