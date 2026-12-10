import os
import sys
import time
import urllib.request

from maison import db


def main():
    mode = sys.argv[1]
    if mode == "worker":
        with db.connect() as conn:
            row = conn.execute("SELECT updated FROM heartbeat WHERE id=1").fetchone()
        if not row or time.time() - row[0] > 15:
            raise SystemExit(1)
    else:
        url = "http://localhost:8081/healthz" if mode == "shipping" else "http://localhost:8080/readyz"
        with urllib.request.urlopen(url, timeout=3) as response:
            if response.status != 200:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
