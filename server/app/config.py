"""Runtime configuration, loaded from environment / a local .env file."""

import os
from pathlib import Path


def _load_dotenv() -> None:
    """Minimal .env loader so we don't add python-dotenv as a dependency.

    Looks for a `.env` next to the `server/` directory and populates any keys
    that are not already present in the environment.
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


ORACLE_USER = os.environ.get("ORACLE_USER", "concordance")
ORACLE_PASSWORD = os.environ.get("ORACLE_PASSWORD", "concordance")
ORACLE_DSN = os.environ.get("ORACLE_DSN", "localhost:1521/XEPDB1")

# Connection pool sizing.
POOL_MIN = int(os.environ.get("ORACLE_POOL_MIN", "1"))
POOL_MAX = int(os.environ.get("ORACLE_POOL_MAX", "4"))

_cors = os.environ.get("API_CORS_ORIGINS", "*")
CORS_ORIGINS = ["*"] if _cors.strip() == "*" else [o.strip() for o in _cors.split(",") if o.strip()]
