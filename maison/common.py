import json
import os
import time
from pathlib import Path


def log(event, **fields):
    print(json.dumps({"time": time.time(), "event": event, **fields}, ensure_ascii=False), flush=True)


def admin_token():
    token = Path(os.environ.get("ADMIN_TOKEN_FILE", "/run/secrets/admin_token")).read_text().strip()
    if len(token) < 32:
        raise RuntimeError("Legalább 32 karakteres generált titok szükséges.")
    return token
