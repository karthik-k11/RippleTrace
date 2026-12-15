import json

from rippletrace.ingestion import build_manifest, sha256_file, write_manifest
from rippletrace.registry import load_registry


def test_build_manifest_discovers_hashes_and_inspects_csv(tmp_path):
    config_dir = tmp_path / "config"
    data_dir = tmp_path / "data"
    config_dir.mkdir()
    data_dir.mkdir()
    source_file = data_dir / "sample.csv"
    source_file.write_text("station,value\nA,1\n", encoding="utf-8")

    registry_file = config_dir / "registry.json"
    registry_file.write_text(
        json.dumps({
            "schema_version": "rippletrace.registry.v1",
            "sources": [{
                "source": {
                    "source_id": "SAMPLE",
                    "name": "Sample CSV",
                    "format": "CSV",
                    "license": {
                        "status": "KNOWN",
                        "name": "Test data license",
                        "redistribution_allowed": True,
                    },
                },
                "local_references": ["../data/sample.csv"],
            }],
        }),
        encoding="utf-8",
    )

    original_contents = source_file.read_bytes()
    manifest = build_manifest(load_registry(registry_file))

    assert manifest["status"] == "PASSED"
    assert manifest["source_count"] == 1
    assert manifest["file_count"] == 1
    assert manifest["files"][0]["inspection"]["row_count"] == 1
    assert manifest["files"][0]["sha256"] == sha256_file(source_file)
    assert source_file.read_bytes() == original_contents

    output_file = write_manifest(manifest, tmp_path / "artifacts" / "run.json")
    assert json.loads(output_file.read_text(encoding="utf-8")) == manifest


def test_manifest_reports_missing_registered_source(tmp_path):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    registry_file = config_dir / "registry.json"
    registry_file.write_text(
        json.dumps({
            "schema_version": "rippletrace.registry.v1",
            "sources": [{
                "source": {
                    "source_id": "MISSING",
                    "name": "Missing CSV",
                    "format": "CSV",
                    "license": {"status": "UNKNOWN"},
                },
                "local_references": ["../data/missing.csv"],
            }],
        }),
        encoding="utf-8",
    )

    manifest = build_manifest(load_registry(registry_file))

    assert manifest["status"] == "FAILED"
    assert manifest["file_count"] == 0
    assert any(
        finding["rule_id"] == "SOURCE_PATH_EMPTY_OR_MISSING"
        for finding in manifest["validation_findings"]
    )