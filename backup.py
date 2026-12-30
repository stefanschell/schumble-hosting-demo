#!/usr/bin/env python3
"""Opt-in Schumble Sites backup script (/usr/local/bin/schumble-backup).

Opens the SQLite database read-only with a busy timeout, snapshots it into
memory via SQLite's online backup API (safe under WAL mode and live writes),
and writes a gzipped SQLite image to stdout.
"""

from __future__ import annotations

import gzip
import os
import sqlite3
import sys
from pathlib import Path


def resolve_db_path() -> Path:
    explicit = os.environ.get("DATA_DIR", "").strip()
    if explicit:
        return Path(explicit) / "app.db"
    return Path("/data/app.db")


def create_backup_bytes(db_path: Path) -> bytes:
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    src = sqlite3.connect(uri, uri=True, timeout=30)
    dst: sqlite3.Connection | None = None
    try:
        dst = sqlite3.connect(":memory:")
        src.backup(dst)
        return gzip.compress(dst.serialize())
    finally:
        if dst is not None:
            dst.close()
        src.close()


def main() -> None:
    data = create_backup_bytes(resolve_db_path())
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
