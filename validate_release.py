"""Validate checksums and execute participant notebooks from a clean directory."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = PROJECT_ROOT / "release-manifest.json"
CHECKSUMS_PATH = PROJECT_ROOT / "checksums.sha256"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_checksums() -> list[Path]:
    manifest = json.loads(MANIFEST_PATH.read_text())
    checksum_contract = {}
    for line in CHECKSUMS_PATH.read_text().splitlines():
        if line.strip():
            digest, relative = line.split(maxsplit=1)
            checksum_contract[relative.strip()] = digest
    manifest_contract = {
        entry["path"]: entry["sha256"] for entry in manifest["notebooks"]
    }
    if checksum_contract != manifest_contract:
        raise RuntimeError("checksums.sha256 does not match release-manifest.json")

    notebooks = []
    for entry in manifest["notebooks"]:
        path = PROJECT_ROOT / entry["path"]
        if not path.is_file():
            raise FileNotFoundError(path)
        if path.stat().st_size != entry["size"]:
            raise RuntimeError(f"Size mismatch: {entry['path']}")
        if sha256(path) != entry["sha256"]:
            raise RuntimeError(f"SHA-256 mismatch: {entry['path']}")
        notebook = json.loads(path.read_text())
        metadata = notebook.get("metadata", {}).get("guardian_standalone", {})
        if metadata.get("archive_sha256") != manifest["runtime_archive_sha256"]:
            raise RuntimeError(f"Embedded runtime mismatch: {entry['path']}")
        if metadata.get("runtime_manifest_sha256") != manifest["runtime_manifest_sha256"]:
            raise RuntimeError(f"Embedded file manifest mismatch: {entry['path']}")
        if metadata.get("runtime_file_manifest") != manifest["runtime_files"]:
            raise RuntimeError(f"Embedded runtime files mismatch: {entry['path']}")
        notebooks.append(path)
    return notebooks


def execute_clean_room(notebooks: list[Path]) -> None:
    with tempfile.TemporaryDirectory(prefix="guardian-participant-") as temp:
        temp_root = Path(temp)
        environment = os.environ.copy()
        environment["IPYTHONDIR"] = str(temp_root / "ipython")
        environment["MPLCONFIGDIR"] = str(temp_root / "matplotlib")
        for source in notebooks:
            target = temp_root / source.name
            shutil.copy2(source, target)
            print(f"[execute] {source.name}")
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "jupyter",
                    "nbconvert",
                    "--execute",
                    "--to",
                    "notebook",
                    "--ExecutePreprocessor.timeout=300",
                    target.name,
                    f"--output=executed-{target.name}",
                ],
                cwd=temp_root,
                env=environment,
                check=True,
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--checksums-only",
        action="store_true",
        help="Verify the release without starting Jupyter kernels.",
    )
    args = parser.parse_args()
    notebooks = validate_checksums()
    print(f"Verified {len(notebooks)} notebook checksums and embedded manifests.")
    if not args.checksums_only:
        execute_clean_room(notebooks)
        print("All notebooks executed successfully from a clean temporary directory.")


if __name__ == "__main__":
    main()
