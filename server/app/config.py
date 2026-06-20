"""Application configuration loaded from environment variables.

Values are read once at import time. A `.env` file (if present next to the
`server/` directory) is loaded manually so we don't add a hard dependency on
python-dotenv.
"""
from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv() -> None:
    """Minimal .env loader: KEY=VALUE lines, ignores comments/blank lines.

    Existing environment variables always win over the file, so you can
    override the file from the shell.
    """
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv()


# ----------------------------- Oracle ---------------------------------
ORACLE_USER = os.environ.get("ORACLE_USER", "concordance")
ORACLE_PASSWORD = os.environ.get("ORACLE_PASSWORD", "concordance")
ORACLE_DSN = os.environ.get("ORACLE_DSN", "localhost:1521/XEPDB1")
ORACLE_POOL_MIN = int(os.environ.get("ORACLE_POOL_MIN", "1"))
ORACLE_POOL_MAX = int(os.environ.get("ORACLE_POOL_MAX", "8"))

# ----------------------------- HTTP -----------------------------------
CORS_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ORIGINS", "http://localhost:9002,http://127.0.0.1:9002"
    ).split(",")
    if origin.strip()
]
APP_HOST = os.environ.get("APP_HOST", "0.0.0.0")
APP_PORT = int(os.environ.get("APP_PORT", "8000"))
