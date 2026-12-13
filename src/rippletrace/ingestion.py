"""Discover, inspect, and record local research source files."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import uuid

from rippletrace.inspector import inspect_dataset
from rippletrace.registry import SourceRegistry, load_registry

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {
    "csv": {".csv"},
    "netcdf": {".nc"},
    "geotiff": {".tif", ".tiff"},
    "shapefile": {".shp"},
    "point_geospatial_unverified": {".shp"},
}


def sha256_file(file_path: str | Path) -> str:
    """Calculate a file's SHA-256 digest using bounded memory."""
    digest = hashlib.sha256()
    with Path(file_path).open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def discover_source_files(
    reference_path: str | Path,
    source_format: str,
) -> list[Path]:
    """Return supported files at a registered path in stable order."""
    path = Path(reference_path)
    if not path.exists():
        return []
    if path.is_file():
        return [path]

    extensions = SUPPORTED_EXTENSIONS.get(source_format.casefold(), set())
    return sorted(
        (
            candidate
            for candidate in path.rglob("*")
            if candidate.is_file() and candidate.suffix.casefold() in extensions
        ),
        key=lambda candidate: candidate.as_posix().casefold(),
    )


def _shapefile_components(shape_path: Path) -> list[Path]:
    """List present files belonging to a Shapefile dataset."""
    return sorted(
        (
            candidate
            for candidate in shape_path.parent.glob(f"{shape_path.stem}.*")
            if candidate.is_file()
        ),
        key=lambda candidate: candidate.suffix.casefold(),
    )


def _manifest_path(file_path: Path, base_path: Path) -> str:
    """Format a path relative to the registry, including parent references."""
    try:
        return os.path.relpath(file_path.resolve(), base_path.resolve()).replace(
            os.sep, "/"
        )
    except ValueError:
        return file_path.resolve().as_posix()


def build_manifest(registry: SourceRegistry) -> dict:
    """Inspect registered local sources and return a JSON-ready manifest."""
    if registry.registry_path is None:
        raise ValueError("The source registry must have a registry file path.")

    registry_base = registry.registry_path.parent
    files = []
    findings = []
    source_records = []

    for source_id in registry.source_ids():
        registration = registry.get_source(source_id)
        source = registration.source
        source_record = {
            "source_id": source_id,
            "name": source.name,
            "organization": source.organization,
            "reference_url": source.reference_url,
            "citation": source.citation,
            "license_status": source.license.status.value,
            "license_name": source.license.name,
            "license_url": source.license.url,
            "redistribution_allowed": source.license.redistribution_allowed,
            "known_limitations": list(source.known_limitations),
            "registered_references": list(registration.local_references),
        }
        source_records.append(source_record)

        if source.license.status.value != "KNOWN":
            findings.append({
                "source_id": source_id,
                "severity": "WARNING",
                "rule_id": "LICENSE_VERIFICATION_REQUIRED",
                "message": (
                    "Source license status is "
                    f"{source.license.status.value}; verify terms before redistribution."
                ),
            })
        for limitation in source.known_limitations:
            findings.append({
                "source_id": source_id,
                "severity": "WARNING",
                "rule_id": "REGISTERED_SOURCE_LIMITATION",
                "message": limitation,
            })

        for reference in registration.local_references:
            resolved = registry.resolve_local_path(source_id, reference)
            discovered = discover_source_files(resolved, registration.source.format)
            if not discovered:
                findings.append({
                    "source_id": source_id,
                    "path": reference,
                    "severity": "ERROR",
                    "rule_id": "SOURCE_PATH_EMPTY_OR_MISSING",
                    "message": "Registered path is missing or contains no supported files.",
                })
                continue

            for source_file in discovered:
                relative_path = _manifest_path(source_file, registry_base)
                file_record = {
                    "source_id": source_id,
                    "registered_reference": reference,
                    "path": relative_path,
                    "format": registration.source.format,
                    "size_bytes": source_file.stat().st_size,
                    "modified_at": datetime.fromtimestamp(
                        source_file.stat().st_mtime, timezone.utc
                    ).isoformat(),
                    "sha256": sha256_file(source_file),
                    "inspection": None,
                    "components": [],
                    "findings": [],
                }

                if source_file.suffix.casefold() == ".shp":
                    components = _shapefile_components(source_file)
                    file_record["components"] = [
                        {
                            "path": _manifest_path(component, registry_base),
                            "size_bytes": component.stat().st_size,
                            "sha256": sha256_file(component),
                        }
                        for component in components
                    ]
                    present_extensions = {
                        component.suffix.casefold() for component in components
                    }
                    for required_extension in (".shx", ".dbf"):
                        if required_extension not in present_extensions:
                            finding = {
                                "source_id": source_id,
                                "path": relative_path,
                                "severity": "WARNING",
                                "rule_id": "SHAPEFILE_COMPONENT_MISSING",
                                "message": (
                                    f"Shapefile component {required_extension} is missing."
                                ),
                            }
                            file_record["findings"].append(finding)
                            findings.append(finding)

                try:
                    file_record["inspection"] = inspect_dataset(source_file)
                except (OSError, RuntimeError, ValueError) as exc:
                    finding = {
                        "source_id": source_id,
                        "path": relative_path,
                        "severity": "ERROR",
                        "rule_id": "DATASET_INSPECTION_FAILED",
                        "message": str(exc),
                    }
                    file_record["findings"].append(finding)
                    findings.append(finding)
                    logger.exception("Dataset inspection failed for %s", relative_path)

                files.append(file_record)

    return {
        "schema_version": "rippletrace.ingestion-manifest.v1",
        "run_id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "registry": registry.registry_path.name,
        "registry_sha256": sha256_file(registry.registry_path),
        "source_count": len(registry),
        "file_count": len(files),
        "validation_finding_count": len(findings),
        "status": "FAILED" if any(
            finding["severity"] == "ERROR" for finding in findings
        ) else ("WARNING" if findings else "PASSED"),
        "sources": source_records,
        "files": files,
        "validation_findings": findings,
    }


def write_manifest(manifest: dict, output_path: str | Path) -> Path:
    """Write a manifest as UTF-8 JSON and return its path."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def main() -> int:
    """Command-line entry point for a local ingestion manifest run."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Inspect registered research datasets and write a manifest."
    )
    parser.add_argument(
        "--registry",
        default="config/dataset_registry.example.json",
        help="Path to the dataset source registry JSON file.",
    )
    parser.add_argument(
        "--output",
        help="Manifest output path (default: artifacts/manifests/<run-id>.json).",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    registry = load_registry(args.registry)
    manifest = build_manifest(registry)
    output_path = args.output or (
        Path("artifacts/manifests") / f"ingestion-{manifest['run_id']}.json"
    )
    written_path = write_manifest(manifest, output_path)
    logger.info(
        "Wrote %s: %s files, %s findings, status %s",
        written_path,
        manifest["file_count"],
        manifest["validation_finding_count"],
        manifest["status"],
    )
    return 1 if manifest["status"] == "FAILED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
