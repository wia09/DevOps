import json
import os
import signal
import time
import urllib.request

from maison import db
from maison.common import admin_token, log


def deliver(job):
    payload = json.dumps({"order_id": job["order_id"]}).encode()
    request = urllib.request.Request(os.environ.get("SHIPPING_URL", "http://shipping:8081") + "/shipments", data=payload,
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + admin_token()})
    with urllib.request.urlopen(request, timeout=3) as response:
        result = json.load(response)
    shipment = result.get("shipment")
    if not isinstance(shipment, str) or not shipment.startswith("SHIP-"):
        raise ValueError("Érvénytelen szállítói válasz")
    return shipment


def main():
    db.initialize()
    admin_token()
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    log("worker_started")
    while running:
        try:
            job = db.claim()
            if job:
                try:
                    shipment = deliver(job)
                    db.finish(job, shipment=shipment)
                    log("job_done", order_id=job["order_id"], attempt=job["attempts"])
                except (OSError, ValueError) as error:
                    # A válasz és a titkok helyett csak a hibatípus kerül naplóba.
                    db.finish(job, error=type(error).__name__)
                    log("job_retry", order_id=job["order_id"], attempt=job["attempts"], error=type(error).__name__)
        except db.sqlite3.Error as error:
            log("worker_db_error", error=type(error).__name__)
        time.sleep(float(os.environ.get("WORKER_INTERVAL", "0.5")))
    log("worker_stopped")


if __name__ == "__main__":
    main()
