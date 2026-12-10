"""A helyi dev monitoring és egy tényleges riasztás ellenőrzése."""
import json
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def get(url):
    with urlopen(url, timeout=5) as response:
        return json.load(response)


def ops(command, *args):
    result = subprocess.run(["docker", "compose", "--env-file", "deploy/dev.env", "exec", "-T", "api", "python", "-m", "maison.ops", command, *args], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def main():
    report = {"checked_utc": datetime.now(timezone.utc).isoformat()}
    token = str(uuid.uuid4()) + str(uuid.uuid4())
    try:
        targets = get("http://localhost:9090/api/v1/targets")["data"]["activeTargets"]
        assert any(t["labels"].get("job") == "maison" and t["health"] == "up" for t in targets)
        report["targets"] = [{"job": t["labels"].get("job"), "health": t["health"], "lastError": t["lastError"]} for t in targets]
        dashboard = get("http://localhost:3000/api/dashboards/uid/maison-orders")["dashboard"]
        assert len(dashboard["panels"]) == 8
        report["dashboard"] = {"uid": dashboard["uid"], "panels": len(dashboard["panels"])}
        ops("fault-on")
        payload = json.dumps({"customer": "Riasztási demó", "items": [{"sku": "phone-b", "quantity": 1}]}).encode()
        req = Request("http://localhost:8080/api/orders", data=payload, headers={"Content-Type": "application/json", "Idempotency-Key": str(uuid.uuid4()), "Order-Token": token})
        with urlopen(req, timeout=5) as response:
            order_id = json.load(response)["id"]
        deadline = time.monotonic() + 50
        while time.monotonic() < deadline:
            alerts = get("http://localhost:9090/api/v1/alerts")["data"]["alerts"]
            firing = [a for a in alerts if a["labels"].get("alertname") == "MaisonDeadLetters" and a["state"] == "firing"]
            if firing:
                break
            time.sleep(1)
        else:
            raise AssertionError("Nem vált firing állapotúvá a MaisonDeadLetters riasztás")
        report["incident"] = {"order_id": order_id, "alert": "MaisonDeadLetters", "state": "firing"}
        ops("fault-off")
        start = time.monotonic()
        ops("retry", order_id)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            req = Request("http://localhost:8080/api/orders/" + order_id, headers={"Authorization": "Bearer " + token})
            with urlopen(req, timeout=5) as response:
                order = json.load(response)
            if order["status"] == "fulfilled":
                break
            time.sleep(0.3)
        else:
            raise AssertionError("A rendelés nem állt helyre")
        report["recovery"] = {"status": order["status"], "duration_seconds": round(time.monotonic()-start, 3)}
        # További scrape-ek között is legyen változó HTTP-számláló.
        for _ in range(12):
            get("http://localhost:8080/api/products")
            time.sleep(1)
        expressions = {"up": 'up{job="maison"}', "http_success_5m": '100*sum(rate(maison_http_requests_total{status!~"5.."}[5m]))/sum(rate(maison_http_requests_total[5m]))', "dead_letters": 'maison_jobs{state="dead"}', "business_slo": '100*maison_slo_good_orders/maison_slo_eligible_orders'}
        report["queries"] = {name: get("http://localhost:9090/api/v1/query?" + urlencode({"query": expr}))["data"]["result"] for name, expr in expressions.items()}
        assert report["queries"]["dead_letters"][0]["value"][1] == "0"
        report["result"] = "PASS"
    finally:
        ops("fault-off")
    out = ROOT / "evidence" / "local" / "observability.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
