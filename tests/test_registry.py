import json

import pytest

from rippletrace.models import (
    DatasetSource,
    LicenseStatus,
    SourceLicense,
)
from rippletrace.registry import (
    DatasetRegistration,
    RegistryValidationError,
    SourceNotFoundError,
    SourceRegistry,
    load_registry,
    validate_registry_entry,
)


def synthetic_registration(
    source_id: str = "TEST_SOURCE",
    local_references: tuple[str, ...] = ("data/test.csv",),
) -> DatasetRegistration:
    source = DatasetSource(
        source_id=source_id,
        name="Synthetic Source",
        format="CSV",
        license=SourceLicense(status=LicenseStatus.UNKNOWN),
    )
    return DatasetRegistration(
        source=source,
        local_references=local_references,
    )


def write_registry(tmp_path, sources):
    path = tmp_path / "registry.json"
    path.write_text(
        json.dumps({"schema_version": "rippletrace.registry.v1", "sources": sources}),
        encoding="utf-8",
    )
    return path


def test_valid_registry_loading(tmp_path):
    source = synthetic_registration()
    entry = {
        "source": {
            "source_id": source.source.source_id,
            "name": source.source.name,
            "format": source.source.format,
            "license": {
                "status": "UNKNOWN",
                "redistribution_allowed": False,
            },
            "organization": None,
            "reference_url": None,
            "citation": None,
            "spatial": None,
            "temporal": None,
            "known_limitations": [],
        },
        "local_references": ["data/test.csv"],
        "validation_profile": "test_csv",
    }
    path = write_registry(tmp_path, [entry])

    registry = load_registry(path)

    assert len(registry) == 1
    assert registry.get_source("TEST_SOURCE").source.name == "Synthetic Source"


def test_unknown_source_id(tmp_path):
    registry = SourceRegistry(
        [synthetic_registration()],
        registry_path=tmp_path / "registry.json",
    )

    with pytest.raises(SourceNotFoundError):
        registry.get_source("UNKNOWN_SOURCE")


def test_duplicate_source_ids():
    with pytest.raises(RegistryValidationError, match="Duplicate source_id"):
        SourceRegistry(
            [
                synthetic_registration("DUPLICATE"),
                synthetic_registration("DUPLICATE"),
            ]
        )


def test_missing_required_fields():
    with pytest.raises(
        RegistryValidationError,
        match="Missing required field: name",
    ):
        validate_registry_entry(
            {
                "source": {
                    "source_id": "TEST_SOURCE",
                    "format": "CSV",
                    "license": {
                        "status": "UNKNOWN",
                        "redistribution_allowed": False,
                    },
                },
                "local_references": [],
            }
        )

    with pytest.raises(
        RegistryValidationError,
        match="Missing required field: license",
    ):
        validate_registry_entry(
            {
                "source": {
                    "source_id": "TEST_SOURCE",
                    "name": "Synthetic Source",
                    "format": "CSV",
                },
                "local_references": [],
            }
        )


def test_relative_path_resolution(tmp_path):
    registry_path = tmp_path / "config" / "registry.json"
    registry_path.parent.mkdir()
    registration = synthetic_registration(
        local_references=("data/test.csv",),
    )
    registry = SourceRegistry(
        [registration],
        registry_path=registry_path,
    )

    resolved = registry.resolve_local_path("TEST_SOURCE")

    assert resolved == (registry_path.parent / "data/test.csv").resolve()


def test_absolute_path_resolution(tmp_path):
    absolute = (tmp_path / "data" / "test.csv").resolve()
    registry = SourceRegistry(
        [
            synthetic_registration(
                local_references=(str(absolute),),
            )
        ]
    )

    resolved = registry.resolve_local_path("TEST_SOURCE")

    assert resolved == absolute


def test_registry_validation_errors(tmp_path):
    with pytest.raises(
        RegistryValidationError,
        match="sources array",
    ):
        write_registry(tmp_path, None)
        load_registry(tmp_path / "registry.json")

    with pytest.raises(
        RegistryValidationError,
        match="Redistribution",
    ):
        validate_registry_entry(
            {
                "source": {
                    "source_id": "BAD_LICENSE",
                    "name": "Bad License Source",
                    "format": "CSV",
                    "license": {
                        "status": "UNKNOWN",
                        "redistribution_allowed": True,
                    },
                },
                "local_references": [],
            }
        )

    with pytest.raises(
        RegistryValidationError,
        match="local_references",
    ):
        validate_registry_entry(
            {
                "source": {
                    "source_id": "BAD_REFS",
                    "name": "Bad References Source",
                    "format": "CSV",
                    "license": {
                        "status": "UNKNOWN",
                        "redistribution_allowed": False,
                    },
                },
                "local_references": "data/test.csv",
            }
        )
