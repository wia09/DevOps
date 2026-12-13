"""Run the committed browser regression suite against a fresh disposable stack."""
import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args, env, log=None):
    result = subprocess.run(args, cwd=ROOT, env=env, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=300)
    if log:
        log.write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Sikertelen parancs: {args[0]}\n{result.stdout[-4000:]}\n{result.stderr[-2000:]}")
    return result.stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", help="Exact verified image; defaults to verification.json image_id")
    parser.add_argument("--output", default="evidence/generated/browser")
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    image = args.image or json.loads((ROOT / "evidence/generated/verification.json").read_text())["image_id"]
    suffix = uuid.uuid4().hex[:8]
    project = "maison-browser-" + suffix
    runtime = ROOT / ".runtime" / project
    secret_dir = runtime / "secrets/dev"
    secret_dir.mkdir(parents=True)
    (secret_dir / "admin_token").write_text(secrets.token_urlsafe(48), encoding="utf-8")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = os.environ | {"COMPOSE_PROJECT_NAME": project, "ENVIRONMENT": "dev", "SECRET_ROOT": str(runtime / "secrets"),
                        "APP_PORT": str(port), "APP_IMAGE": image, "MAISON_BASE_URL": f"http://127.0.0.1:{port}",
                        "BROWSER_REPORT": str(output / "results.json")}
    compose = ["docker", "compose", "-f", str(ROOT / "compose.yaml")]
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "image": image, "isolated_project": project}
    try:
        run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env, output / "startup.txt")
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not npm:
            raise RuntimeError("Node.js/npm is required for browser tests")
        run([npm, "run", "test:browser"], env, output / "test-output.txt")
        result = json.loads((output / "results.json").read_text())
        assert result["stats"]["expected"] == 4 and result["stats"]["unexpected"] == 0
        report |= {"result": "PASS", "passed": 4, "failed": 0, "retried": 0,
                   "flows": ["multi_item_checkout_and_receipt_download", "response_lost_after_commit_reload_idempotent_retry",
                             "invalid_transaction_correction", "mobile_menu_cart_layout"]}
    except Exception as error:
        report |= {"result": "FAIL", "error": str(error)}
        raise
    finally:
        try:
            run(compose + ["logs", "--no-color"], env, output / "application.log")
        finally:
            run(compose + ["down", "--volumes", "--remove-orphans"], env)
            report["finished_utc"] = datetime.now(timezone.utc).isoformat()
            (output / "verification.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
