# Schumble Hosting Demo

A minimal, zero-dependency runnable starter template for **Schumble Sites** (`<slug>.schumble.dev`). Click **Use this template** (recommended for a clean history or a private repo) or **Fork** to start a new project — or deploy `stefanschell/schumble-hosting-demo` directly to test your subdomain.

For the full hosting contract, quotas/limits, additional Dockerfile snippets (Vite/React, Flask), MCP details, and a site-tailored **Copy prompt for AI** button, see the consolidated **[Schumble Sites Guide](https://schumble.dev/sites/guide)** (top-nav **Guide** in `/sites/`).

## What this template demonstrates

Built with only the Python 3.13 standard library so `linux/arm64` builds finish in seconds:

- **`0.0.0.0:$PORT` binding** — listens on `$PORT` (default `8080`) with graceful `SIGTERM` shutdown.
- **Health checks** — returns HTTP `200` on `/` and `/health`.
- **Persistent `/data` storage** — stores a click counter and notes in `/data/app.db` (SQLite in WAL mode; falls back to `./data/app.db` locally).
- **Runtime environment variables** — reads `APP_TITLE` at runtime (set in **Environment** to customize the heading without rebuilding).
- **Opt-in backups** — installs `backup.py` at `/usr/local/bin/schumble-backup` to stream a read-only, gzipped SQLite snapshot to `stdout`.

## Files

| File | Purpose |
|---|---|
| `app.py` | Zero-dependency Python HTTP server (`$PORT`, `/health`, SQLite under `/data`, `APP_TITLE`). |
| `backup.py` | Read-only SQLite snapshot script installed at `/usr/local/bin/schumble-backup`. |
| `Dockerfile` | `linux/arm64`-compatible `python:3.13-slim` image running as non-root `app` user. |
| `test_app.py` | Standard-library `unittest` suite covering HTTP routes, SQLite persistence, and `backup.py`. |
| `.dockerignore` | Excludes local data, tests, and docs from the container build context. |

## Quick deploy on Schumble Sites

1. Open **`https://schumble.dev/sites/`** and select your site.
2. In **Setup**, enter your repository (`<owner>/<repo>` or `stefanschell/schumble-hosting-demo`) and branch `main`, then click **Save settings**.
   - Private repo: tick **Private repository**, copy the read-only SSH deploy key to GitHub (**Settings → Deploy keys**, *Allow write access* unchecked), and save.
   - Defaults (`8080` and `/`) work out of the box; to use `/health` or a custom port, expand **Setup → Advanced container settings**.
3. Click **Deploy** in the site header, then **Open site ↗** once live.
   - Monitor builds and copy failed build logs via **Overview → Deploy History → Copy error for AI**; view container output in **Logs**; restart, stop/start, or roll back from the **Container** dropdown in the site header.
4. Optional — try runtime env vars in **Environment** (`APP_TITLE` = `My First Site`, then **Save & restart**), or test opt-in backups in **Maintenance → Backups** (**Enable backups** → **Back up now** → **Download latest**).
5. Done testing? Open **Maintenance → Reset site…** to wipe the container, `/data`, env vars, saved backup, and repo config while keeping your subdomain and HTTPS certificate.

## Run and test locally

### Python 3.13

```bash
python3 app.py
# Open http://localhost:8080
```

Run the unit tests:

```bash
python3 -m unittest -v
```

Test the backup script locally (requires Python 3.11+ for `sqlite3.Connection.serialize()`):

```bash
DATA_DIR=./data ./backup.py > backup.bin
gunzip -c backup.bin > test.db
sqlite3 test.db "SELECT * FROM counters; SELECT * FROM notes;"
```

### Docker or Podman

```bash
docker build -t schumble-hosting-demo .
docker run --rm -p 8080:8080 -e APP_TITLE="Local Container" -v "$PWD/data:/data" schumble-hosting-demo
```

## Full documentation & AI setup

Everything else — hosting contract details, resource/network limits, Vite/Flask/backup snippets, MCP integration, and the site-tailored **Copy prompt for AI** button (with per-site selector) — lives canonically at **[`https://schumble.dev/sites/guide`](https://schumble.dev/sites/guide)**.
