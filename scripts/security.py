"""Digesthez kötött Trivy-vizsgálat és CycloneDX SBOM; nincs Docker-socket átadás."""
import argparse
import json
import subprocess
import os
from datetime import datetime, timezone
from pathlib import Path
from docker_support import docker_path

ROOT = Path(__file__).resolve().parents[1]
SCANNER = "aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"


def run(args):
    subprocess.run(args, cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="maison-orders:dev")
    parser.add_argument("--output", default="evidence/generated/security")
    args = parser.parse_args()
    out = (ROOT / args.output).resolve()
    out.mkdir(parents=True, exist_ok=True)
    runtime = ROOT / ".runtime" / "security"
    runtime.mkdir(parents=True, exist_ok=True)
    image_id = subprocess.check_output(["docker", "image", "inspect", args.image, "--format", "{{.Id}}"], text=True).strip()
    run(["docker", "image", "save", "--output", str(runtime / "image.tar"), image_id])
    scanner = ["docker", "run", "--rm", "--mount", f"type=bind,source={docker_path(ROOT)},target=/work,readonly", "--mount", f"type=bind,source={docker_path(out)},target=/out", "--mount", "type=volume,source=maison-trivy-cache,target=/root/.cache/", SCANNER]
    run(scanner + ["image", "--input", "/work/.runtime/security/image.tar", "--scanners", "vuln", "--format", "json", "--output", "/out/vulnerabilities.json"])
    run(scanner + ["convert", "--format", "cyclonedx", "--output", "/out/sbom.cdx.json", "/out/vulnerabilities.json"])
    run(scanner + ["fs", "--scanners", "secret,misconfig", "--skip-dirs", "/work/.git,/work/.secrets,/work/.runtime,/work/evidence", "--format", "json", "--output", "/out/source-scan.json", "/work"])
    findings = []
    for filename in ("vulnerabilities.json", "source-scan.json"):
        report = json.loads((out / filename).read_text(encoding="utf-8"))
        for result in report.get("Results", []):
            for category in ("Vulnerabilities", "Misconfigurations", "Secrets"):
                for finding in result.get(category, []):
                    if finding.get("Severity") in ("HIGH", "CRITICAL"):
                        findings.append({"file": filename, "target": result.get("Target"), "category": category, "id": finding.get("VulnerabilityID", finding.get("ID", finding.get("RuleID"))), "severity": finding["Severity"]})
    decision = {"scanned_utc": datetime.now(timezone.utc).isoformat(), "image_id": image_id, "scanner": SCANNER, "policy": "Minden HIGH és CRITICAL találat blokkol; nincs kivétellista.", "blocking_findings": findings, "result": "FAIL" if findings else "PASS"}
    (out / "decision.json").write_text(json.dumps(decision, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(decision, ensure_ascii=False))
    if findings:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
