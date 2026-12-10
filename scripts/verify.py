"""Elkülönített, ismételhető bizonyítékgyűjtés. Python 3.12+ és Docker szükséges."""
import argparse
import base64
import hashlib
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from docker_support import docker_path

ROOT = Path(__file__).resolve().parents[1]
BASE = "python:3.13-alpine@sha256:758d04216452bb905dc25d2c34792b88c111eb4306b754a4cabb655293fca8a5"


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
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "project": project, "checks": {}}
    source_files = sorted(p for directory in ("maison", "tests", "scripts", "monitoring", ".github", "deploy") for p in (ROOT / directory).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    source_files += [ROOT / "Dockerfile", ROOT / "compose.yaml", ROOT / "compose.monitoring.yaml"]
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

        # Másik ténylegesen felépített image, azonos séma, majd visszatérés az előzőhöz.
        image_v2 = image + "-v2"
        run(["docker", "build", "--build-arg", "VERSION=evidence-v2", "-t", image_v2, "."], log=output / "build-v2.txt")
        v2_env = env | {"APP_IMAGE": image_v2}
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=v2_env)
        with urlopen(f'http://127.0.0.1:{env["APP_PORT"]}/readyz', timeout=5) as response:
            assert json.load(response)["version"] == "evidence-v2"
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=env)
        with urlopen(f'http://127.0.0.1:{env["APP_PORT"]}/readyz', timeout=5) as response:
            assert json.load(response)["version"] == "evidence-v1"
        assert ops("snapshot") == before
        step("version_upgrade_rollback", {"result": "PASS", "from": "evidence-v1", "to": "evidence-v2", "rollback": "evidence-v1", "data_preserved": True})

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
            for target in (restore_env, env):
                run(compose + ["down", "--volumes", "--remove-orphans"], env=target)


if __name__ == "__main__":
    main()
