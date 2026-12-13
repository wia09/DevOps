"""Gitből olvasó, helyi Compose GitOps vezérlő. A gazdagépen fut, Docker-jogosultsággal."""
import argparse
import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def command(args, *, binary=False, env=None, timeout=300):
    try:
        result = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=not binary, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"A parancs túllépte a {timeout} másodperces időkorlátot: {args[0]}") from error
    if result.returncode:
        raise RuntimeError(f"Sikertelen parancs: {' '.join(args)}\n{result.stderr}")
    return result.stdout if binary else result.stdout.strip()


@contextmanager
def environment_lock(runtime, name):
    """Kernel lock: process death releases ownership; never unlink the lock file."""
    runtime = Path(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    path = runtime / (name + ".lock")
    if path.is_dir():
        raise RuntimeError("Régi könyvtárzár található. Állítsd le a régi vezérlőt; ellenőrzés után távolítsd el az üres könyvtárat.")
    with path.open("a+b") as handle:
        if handle.seek(0, 2) == 0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError("A környezethez már fut vezérlő; ne indíts másodikat.") from error
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def reconcile(environment, ref, fetch=False):
    if fetch:
        command(["git", "fetch", "--prune", "origin"])
    commit = command(["git", "rev-parse", "--verify", ref + "^{commit}"])
    desired = json.loads(command(["git", "show", f"{commit}:deploy/{environment}.json"]))
    image = desired.get("image")
    build = desired.get("build_from_git") is True
    if build:
        version = desired.get("release", "")
        if not re.fullmatch(r"[a-zA-Z0-9._-]{1,60}", version):
            raise RuntimeError("Érvénytelen kiadási verzió")
    elif not image or not re.fullmatch(r"(?:ghcr\.io/wia09/devops@)?sha256:[0-9a-f]{64}", image):
        raise RuntimeError("Gitből építés, projekt GHCR digest vagy helyi image SHA-256 azonosító szükséges.")
    runtime = ROOT / ".runtime" / "gitops"
    runtime.mkdir(parents=True, exist_ok=True)
    with environment_lock(runtime, environment):
        snapshots = runtime / "snapshots-v2"
        snapshots.mkdir(exist_ok=True)
        snapshot = snapshots / commit
        with environment_lock(runtime, "snapshot-" + commit):
            if not snapshot.exists():
                archive = command(["git", "archive", "--format=tar", commit], binary=True)
                # Only a complete checkout gets the final name. A crash during
                # extraction leaves an unused temporary directory, never a cache hit.
                with tempfile.TemporaryDirectory(prefix="." + commit + "-", dir=snapshots) as temp:
                    checkout = Path(temp) / "checkout"
                    checkout.mkdir()
                    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
                        tar.extractall(checkout, filter="data")
                    checkout.rename(snapshot)
        env = os.environ | {"COMPOSE_PROJECT_NAME": "maison-" + environment, "ENVIRONMENT": environment,
                            "SECRET_ROOT": str(ROOT / ".secrets"), "APP_PORT": "8082" if environment == "staging" else "8080"}
        if build:
            # A build a Git-archívumból készül, a munkakönyvtár eltéréseitől függetlenül.
            tag = "maison-orders:git-" + commit
            cached = snapshot / ".built-image-id"
            image = cached.read_text().strip() if cached.exists() else None
            probe = subprocess.run(["docker", "image", "inspect", image], capture_output=True) if image else None
            if not probe or probe.returncode:
                command(["docker", "build", "--build-arg", "VERSION=" + version, "--build-arg", "REVISION=" + commit, "-t", tag, str(snapshot)])
                image = command(["docker", "image", "inspect", tag, "--format", "{{.Id}}"])
                cached.write_text(image, encoding="utf-8")
        env["APP_IMAGE"] = image
        if image.startswith("ghcr.io/"):
            command(["docker", "pull", image])
        else:
            command(["docker", "image", "inspect", image])
        compose = ["docker", "compose", "-f", str(snapshot / "compose.yaml")]
        command(compose + ["config", "--quiet"], env=env)
        command(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "90"], env=env)
        # A healthcheck után üzleti útvonal is szükséges, állapotmódosítás nélkül.
        command(compose + ["exec", "-T", "api", "python", "-c", "import json,urllib.request; r=json.load(urllib.request.urlopen('http://localhost:8080/api/products')); assert len(r)==3"], env=env)
        result = {"result": "PASS", "commit": commit, "environment": environment, "image": image, "checked_utc": datetime.now(timezone.utc).isoformat()}
        (runtime / (environment + "-last-success.json")).write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result), flush=True)
        return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--environment", choices=["dev", "staging"], default="staging")
    parser.add_argument("--ref", default="origin/main")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--interval", type=int, default=30)
    args = parser.parse_args()
    if args.interval < 5:
        parser.error("Legalább 5 másodperces intervallum szükséges")
    while True:
        try:
            reconcile(args.environment, args.ref, args.fetch)
        except Exception as error:
            print(json.dumps({"result": "FAIL", "error": str(error)}), flush=True)
            if not args.watch:
                raise SystemExit(1)
        if not args.watch:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
