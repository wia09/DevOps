"""A Docker Desktop Hyper-V és WSL2 host útvonalainak felismerése."""
import os
import subprocess
from pathlib import Path

_prefix = None
BASE = "python:3.13-alpine@sha256:758d04216452bb905dc25d2c34792b88c111eb4306b754a4cabb655293fca8a5"


def docker_path(path):
    global _prefix
    target = Path(path).resolve()
    if os.name != "nt":
        return str(target)
    value = target.as_posix()
    if _prefix is None:
        root = Path(__file__).resolve().parents[1].as_posix()
        for prefix in ("/host_mnt", "/run/desktop/mnt/host"):
            source = prefix + "/" + root[0].lower() + root[2:]
            result = subprocess.run(["docker", "run", "--rm", "--mount", f"type=bind,source={source},target=/work,readonly", BASE, "python", "-c", "from pathlib import Path; assert Path('/work/Dockerfile').is_file()"], capture_output=True, timeout=30)
            if result.returncode == 0:
                _prefix = prefix
                break
        if _prefix is None:
            raise RuntimeError("Nem található a Docker Desktop host-megosztása. Helyi Linux container engine szükséges.")
    return _prefix + "/" + value[0].lower() + value[2:]
