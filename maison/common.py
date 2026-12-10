import json
import os
import secrets
import time
from functools import lru_cache
from pathlib import Path


def log(event, **fields):
    print(json.dumps({"time": time.time(), "event": event, **fields}, ensure_ascii=False), flush=True)


@lru_cache(maxsize=1)
def admin_token():
    token = Path(os.environ.get("ADMIN_TOKEN_FILE", "/run/secrets/admin_token")).read_text().strip()
    if len(token) < 32:
        raise RuntimeError("Legalább 32 karakteres generált titok szükséges.")
    return token


def authorized(header):
    # A HTTP-fejléc nem ASCII szövegét is szabályos elutasítással kezeljük.
    return secrets.compare_digest(header.encode("utf-8"), ("Bearer " + admin_token()).encode("utf-8"))
