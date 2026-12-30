"""Minimal starter app for Schumble Sites (<slug>.schumble.dev).

Uses only the Python standard library so container builds on linux/arm64 finish
in seconds. Demonstrates every piece of the Schumble Sites contract:

- Listens on 0.0.0.0:$PORT (default 8080)
- Serves HTTP 200 on / and /health
- Persists state in SQLite under /data (falls back to ./data when run locally)
- Reads optional runtime environment variables (APP_TITLE)
- Ships an opt-in backup script at /usr/local/bin/schumble-backup (backup.py)
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import html
import json
import os
import platform
import signal
import sqlite3
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

MAX_BODY_BYTES = 4096
MAX_NOTE_LENGTH = 200
MAX_NOTES_SHOWN = 25


def resolve_data_dir() -> Path:
    """Use DATA_DIR if set, /data inside containers, or ./data when run locally."""
    explicit = os.environ.get("DATA_DIR", "").strip()
    if explicit:
        return Path(explicit)
    container_data = Path("/data")
    if container_data.is_dir() and os.access(container_data, os.W_OK):
        return container_data
    return Path(__file__).resolve().parent / "data"


class Store:
    """Thread-safe SQLite store for the demo click counter and notes."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=30000")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS counters (
                    name TEXT PRIMARY KEY,
                    value INTEGER NOT NULL
                )
                """
            )
            conn.execute(
                "INSERT OR IGNORE INTO counters (name, value) VALUES ('clicks', 0)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )

    def get_state(self) -> tuple[int, list[dict[str, object]]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM counters WHERE name = 'clicks'"
            ).fetchone()
            clicks = int(row["value"]) if row else 0
            note_rows = conn.execute(
                "SELECT id, body, created_at FROM notes ORDER BY id DESC LIMIT ?",
                (MAX_NOTES_SHOWN,),
            ).fetchall()
            notes = [
                {
                    "id": int(r["id"]),
                    "body": str(r["body"]),
                    "created_at": str(r["created_at"]),
                }
                for r in note_rows
            ]
            return clicks, notes

    def increment_clicks(self) -> int:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE counters SET value = value + 1 WHERE name = 'clicks'"
            )
            row = conn.execute(
                "SELECT value FROM counters WHERE name = 'clicks'"
            ).fetchone()
            return int(row["value"]) if row else 0

    def add_note(self, raw_body: str) -> None:
        body = " ".join(raw_body.split())[:MAX_NOTE_LENGTH]
        if not body:
            return
        with self._lock, self._connect() as conn:
            conn.execute("INSERT INTO notes (body) VALUES (?)", (body,))

    def delete_note(self, note_id: int) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))


def render_page(store: Store, *, port: int) -> str:
    clicks, notes = store.get_state()
    custom_title = os.environ.get("APP_TITLE", "").strip()
    title = custom_title or "Schumble Sites Starter"
    title_source = "from APP_TITLE env var" if custom_title else "default (set APP_TITLE in /sites/)"
    py_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

    if notes:
        notes_html = "\n".join(
            f"""
            <li class="note">
              <div>
                <p class="note-body">{html.escape(str(n["body"]), quote=True)}</p>
                <span class="note-time">{html.escape(str(n["created_at"]), quote=True)} UTC</span>
              </div>
              <form method="post" action="/notes/delete">
                <input type="hidden" name="id" value="{int(n["id"])}">
                <button type="submit" class="btn-ghost" aria-label="Delete note">Remove</button>
              </form>
            </li>
            """
            for n in notes
        )
    else:
        notes_html = '<li class="empty">No notes yet. Add one above and redeploy to see it persist in <code>/data</code>.</li>'

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title, quote=True)}</title>
  <style>
    :root {{
      color-scheme: light dark;
      --bg: #f8fafc;
      --card: #ffffff;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #64748b;
      --accent: #0284c7;
      --accent-hover: #0369a1;
      --code-bg: #f1f5f9;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #09090b;
        --card: #18181b;
        --border: #27272a;
        --text: #f4f4f5;
        --muted: #a1a1aa;
        --accent: #38bdf8;
        --accent-hover: #0ea5e9;
        --code-bg: #27272a;
      }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      padding: 2rem 1rem 4rem;
    }}
    main {{
      max-width: 40rem;
      margin: 0 auto;
      display: grid;
      gap: 1.25rem;
    }}
    header {{
      display: grid;
      gap: 0.35rem;
    }}
    h1 {{
      margin: 0;
      font-size: 1.75rem;
      letter-spacing: -0.02em;
    }}
    h2 {{
      margin: 0 0 0.75rem;
      font-size: 1rem;
    }}
    .subtitle {{
      margin: 0;
      color: var(--muted);
      font-size: 0.95rem;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      padding: 1.25rem;
    }}
    .counter-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      flex-wrap: wrap;
    }}
    .counter-value {{
      font-size: 2rem;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      margin: 0;
    }}
    .note-form {{
      display: flex;
      gap: 0.5rem;
      margin-bottom: 1rem;
    }}
    input[type="text"] {{
      flex: 1;
      min-width: 0;
      padding: 0.55rem 0.75rem;
      border-radius: 0.5rem;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
      font: inherit;
      font-size: 0.9rem;
    }}
    button {{
      font: inherit;
      font-size: 0.875rem;
      font-weight: 600;
      cursor: pointer;
      border-radius: 0.5rem;
      border: none;
      padding: 0.55rem 0.95rem;
      background: var(--accent);
      color: #ffffff;
    }}
    @media (prefers-color-scheme: dark) {{
      button {{ color: #09090b; }}
    }}
    button:hover {{ background: var(--accent-hover); }}
    .btn-ghost {{
      background: transparent;
      color: var(--muted);
      border: 1px solid var(--border);
      padding: 0.3rem 0.6rem;
      font-size: 0.78rem;
      font-weight: 500;
    }}
    .btn-ghost:hover {{
      background: var(--code-bg);
      color: var(--text);
    }}
    ul {{
      list-style: none;
      padding: 0;
      margin: 0;
      display: grid;
      gap: 0.6rem;
    }}
    .note {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
      padding-top: 0.6rem;
      border-top: 1px solid var(--border);
    }}
    .note-body {{ margin: 0; word-break: break-word; }}
    .note-time {{ font-size: 0.75rem; color: var(--muted); }}
    .empty {{
      margin: 0;
      color: var(--muted);
      font-size: 0.9rem;
    }}
    dl {{
      display: grid;
      grid-template-columns: auto 1fr;
      gap: 0.4rem 1rem;
      margin: 0;
      font-size: 0.85rem;
    }}
    dt {{ color: var(--muted); }}
    dd {{ margin: 0; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; word-break: break-all; }}
    code {{
      background: var(--code-bg);
      padding: 0.1rem 0.35rem;
      border-radius: 0.25rem;
      font-size: 0.85em;
    }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>{html.escape(title, quote=True)}</h1>
      <p class="subtitle">
        Minimal zero-dependency Python app running in a rootless container on Schumble Sites.
      </p>
    </header>

    <section class="card">
      <h2>Persistent Counter</h2>
      <div class="counter-row">
        <p class="counter-value">{clicks}</p>
        <form method="post" action="/increment">
          <button type="submit">+1 click</button>
        </form>
      </div>
    </section>

    <section class="card">
      <h2>Persistent Notes</h2>
      <form class="note-form" method="post" action="/notes">
        <input
          type="text"
          name="body"
          maxlength="{MAX_NOTE_LENGTH}"
          placeholder="Write a short note saved in /data/app.db…"
          required
        >
        <button type="submit">Add</button>
      </form>
      <ul>
        {notes_html}
      </ul>
    </section>

    <section class="card">
      <h2>Runtime Details</h2>
      <dl>
        <dt>Port</dt>
        <dd>{port}</dd>
        <dt>SQLite path</dt>
        <dd>{html.escape(str(store.db_path), quote=True)}</dd>
        <dt>Title</dt>
        <dd>{html.escape(title_source, quote=True)}</dd>
        <dt>Runtime</dt>
        <dd>Python {html.escape(py_version, quote=True)} ({html.escape(platform.machine(), quote=True)})</dd>
        <dt>Health check</dt>
        <dd><a href="/health">/health</a></dd>
        <dt>Backup script</dt>
        <dd><code>/usr/local/bin/schumble-backup</code></dd>
      </dl>
    </section>
  </main>
</body>
</html>
"""


def make_handler(store: Store, port: int) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _send_headers(self, status: int, content_type: str, length: int) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()

        def _redirect_home(self) -> None:
            self.send_response(HTTPStatus.SEE_OTHER)
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _read_form(self) -> dict[str, list[str]]:
            raw_len = self.headers.get("Content-Length", "0")
            try:
                length = int(raw_len)
            except ValueError:
                return {}
            if length <= 0 or length > MAX_BODY_BYTES:
                return {}
            body = self.rfile.read(length).decode("utf-8", errors="replace")
            return parse_qs(body)

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/":
                payload = render_page(store, port=port).encode("utf-8")
                self._send_headers(HTTPStatus.OK, "text/html; charset=utf-8", len(payload))
                self.wfile.write(payload)
            elif path == "/health":
                clicks, notes = store.get_state()
                payload = json.dumps(
                    {"status": "ok", "clicks": clicks, "notes": len(notes)}
                ).encode("utf-8")
                self._send_headers(
                    HTTPStatus.OK, "application/json; charset=utf-8", len(payload)
                )
                self.wfile.write(payload)
            elif path == "/favicon.ico":
                self.send_response(HTTPStatus.NO_CONTENT)
                self.end_headers()
            else:
                payload = b"Not found\n"
                self._send_headers(
                    HTTPStatus.NOT_FOUND, "text/plain; charset=utf-8", len(payload)
                )
                self.wfile.write(payload)

        def do_POST(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/increment":
                store.increment_clicks()
                self._redirect_home()
            elif path == "/notes":
                form = self._read_form()
                body = (form.get("body") or [""])[0]
                store.add_note(body)
                self._redirect_home()
            elif path == "/notes/delete":
                form = self._read_form()
                raw_id = (form.get("id") or [""])[0]
                try:
                    note_id = int(raw_id)
                except ValueError:
                    note_id = -1
                if note_id > 0:
                    store.delete_note(note_id)
                self._redirect_home()
            else:
                payload = b"Not found\n"
                self._send_headers(
                    HTTPStatus.NOT_FOUND, "text/plain; charset=utf-8", len(payload)
                )
                self.wfile.write(payload)

    return Handler


def create_server(
    host: str = "0.0.0.0",
    port: int | None = None,
    data_dir: Path | None = None,
) -> ThreadingHTTPServer:
    resolved_port = int(os.environ.get("PORT", "8080")) if port is None else port
    resolved_dir = resolve_data_dir() if data_dir is None else data_dir
    store = Store(resolved_dir / "app.db")

    class ReusableThreadingHTTPServer(ThreadingHTTPServer):
        allow_reuse_address = True
        daemon_threads = True

    return ReusableThreadingHTTPServer((host, resolved_port), make_handler(store, resolved_port))


def main() -> None:
    server = create_server()
    host, port = server.server_address[:2]
    print(f"Listening on http://{host}:{port}", flush=True)

    shutting_down = threading.Event()

    def handle_signal(signum: int, _frame: object) -> None:
        if shutting_down.is_set():
            return
        shutting_down.set()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    try:
        server.serve_forever()
    finally:
        if shutting_down.is_set():
            print("Shutting down cleanly...", flush=True)
        server.server_close()


if __name__ == "__main__":
    main()
