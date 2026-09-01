"""Rebuild the participant release manifest from generated notebooks."""

from __future__ import annotations

import hashlib
import json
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


def main() -> None:
    previous = json.loads(MANIFEST_PATH.read_text())
    notebook_paths = sorted((PROJECT_ROOT / "labs").glob("*.ipynb"))
    if not notebook_paths:
        raise RuntimeError("No participant notebooks found")

    metadata = [
        json.loads(path.read_text())["metadata"]["guardian_standalone"]
        for path in notebook_paths
    ]
    first = metadata[0]
    for entry in metadata[1:]:
        for key in (
            "archive_sha256",
            "runtime_manifest_sha256",
            "runtime_file_manifest",
        ):
            if entry[key] != first[key]:
                raise RuntimeError(f"Notebooks disagree on {key}")

    notebooks = [
        {
            "path": str(path.relative_to(PROJECT_ROOT)),
            "sha256": sha256(path),
            "size": path.stat().st_size,
        }
        for path in notebook_paths
    ]
    manifest = {
        "schema_version": previous["schema_version"],
        "release_id": previous["release_id"],
        "guardian_version": previous["guardian_version"],
        "runtime_archive_sha256": first["archive_sha256"],
        "runtime_manifest_sha256": first["runtime_manifest_sha256"],
        "external_data_required": False,
        "rcaeval_375_context_dataset_included": False,
        "runtime_files": first["runtime_file_manifest"],
        "notebooks": notebooks,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")
    CHECKSUMS_PATH.write_text(
        "".join(f'{entry["sha256"]}  {entry["path"]}\n' for entry in notebooks)
    )
    print(f"Updated release metadata for {len(notebooks)} notebooks.")


if __name__ == "__main__":
    main()
