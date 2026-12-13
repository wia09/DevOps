"""Elkülönített, ismételhető bizonyítékgyűjtés. Python 3.12+ és Docker szükséges."""
import argparse
import base64
import hashlib
import io
import json
import os
import secrets
import socket
import subprocess
import sys
import tarfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from docker_support import docker_path

ROOT = Path(__file__).resolve().parents[1]
BASE = "python:3.13-alpine@sha256:758d04216452bb905dc25d2c34792b88c111eb4306b754a4cabb655293fca8a5"
BASELINE_COMMIT = "934c631ec6481c25f70d7a32909c274d523fcd01"  # Published v1.1.0, before receipt export.


def run(args, *, env=None, log=None):
    result = subprocess.run(args, cwd=ROOT, env=env, text=True, encoding="utf-8", errors="replace", stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    if log:
        log.write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Sikertelen parancs: {' '.join(args)}\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}")
    return result.stdout.strip()


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def http(base, path, *, payload=None, token=None, key=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
        headers["Order-Token"] = token
    if key:
        headers["Idempotency-Key"] = key
    req = Request(base + path, data=json.dumps(payload).encode() if payload is not None else None, headers=headers)
    try:
        response = urlopen(req, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="evidence/generated")
    parser.add_argument("--keep", action="store_true", help="Az elkülönített tesztkörnyezet megtartása")
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    suffix = uuid.uuid4().hex[:8]
    project = "maison-check-" + suffix
    runtime = ROOT / ".runtime" / project
    secret_dir = runtime / "secrets" / "dev"
    secret_dir.mkdir(parents=True)
    (secret_dir / "admin_token").write_text(secrets.token_urlsafe(48), encoding="utf-8")
    image = "maison-orders:check-" + suffix
    env = os.environ | {"COMPOSE_PROJECT_NAME": project, "ENVIRONMENT": "dev", "SECRET_ROOT": str(runtime / "secrets"), "APP_PORT": str(port()), "APP_IMAGE": image}
    compose = ["docker", "compose", "-f", str(ROOT / "compose.yaml")]
    restore_env = env | {"COMPOSE_PROJECT_NAME": project + "-restore", "APP_PORT": str(port())}
    system_env = env | {"COMPOSE_PROJECT_NAME": project + "-system-restore", "APP_PORT": str(port())}
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "project": project, "checks": {}}
    source_files = sorted(p for directory in ("maison", "tests", "tests-ui", "scripts", "monitoring", ".github", "deploy") for p in (ROOT / directory).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    source_files += [ROOT / name for name in ("Dockerfile", "compose.yaml", "compose.monitoring.yaml", "package.json", "package-lock.json", "playwright.config.cjs")]
    report["source_hashes"] = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files if p.exists()}

    def step(name, value):
        report["checks"][name] = value
        print(name + ": PASS", flush=True)

    def ops(command, *extra, target_env=None):
        return json.loads(run(compose + ["exec", "-T", "api", "python", "-m", "maison.ops", command, *extra], env=target_env or env))

    try:
        run(["docker", "run", "--rm", "--mount", f"type=bind,source={docker_path(ROOT)},target=/work,readonly", "-w", "/work", BASE, "python", "-m", "unittest", "discover", "-v"], log=output / "unit-tests.txt")
        step("unit_tests", {"result": "PASS", "log": "unit-tests.txt"})
        run(["docker", "build", "--build-arg", "VERSION=evidence-v1", "-t", image, "."], log=output / "build.txt")
        image_id = run(["docker", "image", "inspect", image, "--format", "{{.Id}}"])
        report["image_id"] = image_id
        run(compose + ["config", "--quiet"], env=env)
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=env, log=output / "startup.txt")
        step("clean_start", {"result": "PASS", "isolated_project": project})
        step("user_flow", ops("smoke"))
        step("outage_recovery", ops("recovery"))
        run(compose + ["stop", "worker"], env=env)
        ops("crash-window")
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=env)
        step("external_commit_before_worker_ack", ops("verify-crash-window"))
        before = ops("snapshot")
        run(compose + ["up", "-d", "--no-build", "--force-recreate", "--wait", "--wait-timeout", "90"], env=env)
        assert ops("snapshot") == before
        step("container_recreation_persistence", {"result": "PASS", "orders": len(before["orders"])})

        # Rendelési DB mentése és visszatöltése egy teljesen új volume-ba.
        # A szállítói állapot külön rendszer: a tesztben minden feladat kész a mentés előtt.
        assert all(order["status"] == "fulfilled" for order in before["orders"])
        backup_result = ops("backup", "/tmp/orders-backup.db")
        encoded = run(compose + ["exec", "-T", "api", "python", "-c", "import base64; from pathlib import Path; print(base64.b64encode(Path('/tmp/orders-backup.db').read_bytes()).decode())"], env=env)
        (runtime / "orders-backup.db").write_bytes(base64.b64decode(encoded))
        started = time.monotonic()
        restore_result = json.loads(run(compose + ["run", "--rm", "--no-deps", "--volume", f"{docker_path(runtime)}:/backup:ro", "api", "python", "-m", "maison.ops", "restore", "/backup/orders-backup.db"], env=restore_env))
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=restore_env)
        assert ops("snapshot", target_env=restore_env) == before
        step("backup_restore", backup_result | restore_result | {"result": "PASS", "snapshot_equal": True, "rto_seconds": round(time.monotonic()-started, 3), "rpo_orders": 0, "scope": "orders database, completed jobs"})

        # A real source-level change: v1.1.0 has no receipt endpoint; candidate does.
        baseline = runtime / "baseline"
        baseline.mkdir()
        archive = subprocess.check_output(["git", "archive", "--format=tar", BASELINE_COMMIT], cwd=ROOT, timeout=30)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(baseline, filter="data")
        baseline_image = image + "-baseline"
        run(["docker", "build", "--build-arg", "VERSION=v1.1.0-baseline", "--build-arg", "REVISION=" + BASELINE_COMMIT, "-t", baseline_image, str(baseline)], log=output / "build-baseline.txt")
        base_url = f'http://127.0.0.1:{env["APP_PORT"]}'
        receipt_token, receipt_key = secrets.token_urlsafe(48), str(uuid.uuid4())
        status, receipt_order = http(base_url, "/api/orders", payload={"customer": "Rollback receipt test", "items": [{"sku": "phone-a", "quantity": 1}]}, token=receipt_token, key=receipt_key)
        assert status == 201
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            status, data = http(base_url, "/api/orders/" + receipt_order["id"], token=receipt_token)
            if data.get("status") == "fulfilled":
                break
            time.sleep(.2)
        assert data["status"] == "fulfilled"
        before = ops("snapshot")
        receipt_path = "/api/orders/" + receipt_order["id"] + "/receipt"
        baseline_env = env | {"APP_IMAGE": baseline_image}
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=baseline_env)
        assert http(base_url, "/readyz")[1]["version"] == "v1.1.0-baseline"
        assert http(base_url, receipt_path, token=receipt_token)[0] == 404
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=env)
        status, receipt = http(base_url, receipt_path, token=receipt_token)
        assert status == 200 and receipt["order_id"] == receipt_order["id"] and receipt["receipt_version"] == 1
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=baseline_env)
        assert http(base_url, receipt_path, token=receipt_token)[0] == 404
        assert ops("snapshot", target_env=baseline_env) == before
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=env)
        assert http(base_url, receipt_path, token=receipt_token)[0] == 200
        assert ops("snapshot") == before
        step("version_upgrade_rollback", {"result": "PASS", "baseline_source_commit": BASELINE_COMMIT,
             "baseline_image_id": run(["docker", "image", "inspect", baseline_image, "--format", "{{.Id}}"]),
             "candidate_image_id": image_id, "functional_change": "authenticated downloadable shipping receipt endpoint",
             "endpoint_statuses": [404, 200, 404, 200], "order_id": receipt_order["id"], "data_preserved": True})

        # Rövid, reprodukálható HTTP-mérés; nem production kapacitásbecslés.
        latencies = []
        for _ in range(100):
            start = time.perf_counter()
            with urlopen(f'http://127.0.0.1:{env["APP_PORT"]}/api/products', timeout=5) as response:
                assert response.status == 200 and len(json.load(response)) == 3
            latencies.append(time.perf_counter()-start)
        step("http_sample", {"result": "PASS", "requests": 100, "errors": 0, "concurrency": 1, "p95_ms": round(sorted(latencies)[94]*1000, 3)})
        with urlopen(f'http://127.0.0.1:{env["APP_PORT"]}/metrics', timeout=5) as response:
            exposition = response.read().decode()
            (output / "metrics.prom").write_text(exposition, encoding="utf-8")
            assert f'maison_jobs{{state="done"}} {len(before["orders"])}' in exposition
        step("metrics", {"result": "PASS", "file": "metrics.prom"})

        # Full disaster recovery, including a queued job and a receipt accepted
        # externally but not ACKed locally. Fence ALL original writers first.
        run(compose + ["stop", "worker"], env=env)
        window = ops("system-recovery-window")  # Synthetic tokens stay in memory.
        run(compose + ["stop", "api", "shipping"], env=env)
        original_shipping = project + "_shipping:/shipping"
        packed = json.loads(run(compose + ["run", "--rm", "--no-deps", "--volume", original_shipping,
                            "api", "python", "-m", "maison.recovery", "create", "--quiesced"], env=env))
        bundle = base64.b64decode(packed["archive_base64"], validate=True)
        (runtime / "system-backup.tar.gz").write_bytes(bundle)
        restored_shipping = system_env["COMPOSE_PROJECT_NAME"] + "_shipping:/shipping"
        started = time.monotonic()
        restored = json.loads(run(compose + ["run", "--rm", "--no-deps", "--volume", restored_shipping,
                          "--volume", f"{docker_path(runtime)}:/backup:ro", "api", "python", "-m", "maison.recovery",
                          "restore", "/backup/system-backup.tar.gz"], env=system_env))
        assert restored["snapshot_equal"] and restored["manifest"] == packed["manifest"]
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=system_env)
        restored_url = f'http://127.0.0.1:{system_env["APP_PORT"]}'
        for item in window.values():
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                _, data = http(restored_url, "/api/orders/" + item["id"], token=item["token"])
                if data.get("status") == "fulfilled":
                    break
                time.sleep(.2)
            assert data["status"] == "fulfilled"
            if "shipment" in item:
                assert data["shipment"] == item["shipment"] and data["attempts"] == 2
        system_snapshot = json.loads(run(compose + ["run", "--rm", "--no-deps", "--volume", restored_shipping,
                          "api", "python", "-m", "maison.recovery", "inspect"], env=system_env))
        original_snapshot = packed["manifest"]["snapshot"]
        assert system_snapshot["stocks"] == original_snapshot["stocks"]
        assert [(o["id"],o["total"]) for o in system_snapshot["orders"]] == [(o["id"],o["total"]) for o in original_snapshot["orders"]]
        assert all(o["status"] == "fulfilled" for o in system_snapshot["orders"])
        assert len(system_snapshot["shipments"]) == len(original_snapshot["shipments"]) + 1
        accepted = window["accepted_without_ack"]
        assert [s for s in system_snapshot["shipments"] if s["order_id"] == accepted["id"]] == [{"order_id": accepted["id"], "id": accepted["shipment"]}]
        step("full_system_backup_restore", {"result": "PASS", "snapshot_equal_before_restart": True,
             "writers_fenced": True, "restored_databases": ["orders", "shipping"],
             "initial_job_states": sorted({j["state"] for j in original_snapshot["jobs"]}),
             "queued_order_fulfilled": True, "external_ack_window_recovered": True,
             "same_external_receipt": True, "duplicate_shipments": 0, "stock_preserved": True,
             "rto_seconds": round(time.monotonic()-started,3), "rpo_orders": 0,
             "backup_sha256": hashlib.sha256(bundle).hexdigest(), "final_snapshot": system_snapshot})
        run(compose + ["logs", "--no-color"], env=system_env, log=output / "system-restored.log")
        run(compose + ["logs", "--no-color"], env=env, log=output / "application.log")
        report["result"] = "PASS"
    except Exception as error:
        report["result"] = "FAIL"
        report["error"] = str(error)
        try:
            run(compose + ["logs", "--no-color"], env=env, log=output / "application.log")
        except RuntimeError:
            pass
        raise
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        (output / "verification.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        if not args.keep:
            # Kizárólag a most létrehozott két tesztprojekt Docker-volume-jait törli.
            for target in (system_env, restore_env, env):
                run(compose + ["down", "--volumes", "--remove-orphans"], env=target)


if __name__ == "__main__":
    main()
