"""JSON dataset source registry for RippleTrace."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from rippletrace.models import (
    DatasetSource,
    LicenseStatus,
    SourceLicense,
    SpatialMetadata,
    TemporalMetadata,
)


class RegistryValidationError(ValueError):
    """Raised when a dataset registry entry is incomplete or invalid."""


class SourceNotFoundError(KeyError):
    """Raised when a source identity is not present in the registry."""


@dataclass(frozen=True)
class DatasetRegistration:
    """A source identity paired with optional machine-local file references."""

    source: DatasetSource
    local_references: tuple[str, ...] = ()
    validation_profile: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.source, DatasetSource):
            raise RegistryValidationError(
                "Dataset registration source must be a DatasetSource"
            )

        references = tuple(
            str(reference).strip()
            for reference in self.local_references
        )
        if any(not reference for reference in references):
            raise RegistryValidationError(
                "Local file references must be non-empty strings"
            )
        object.__setattr__(self, "local_references", references)

        if self.validation_profile is not None:
            if not isinstance(self.validation_profile, str):
                raise RegistryValidationError(
                    "validation_profile must be a string"
                )
            profile = self.validation_profile.strip()
            if not profile:
                raise RegistryValidationError(
                    "validation_profile must be non-empty"
                )
            object.__setattr__(self, "validation_profile", profile)


class SourceRegistry:
    """A collection of source registrations keyed by stable source identity."""

    def __init__(
        self,
        registrations: Iterable[DatasetRegistration],
        *,
        registry_path: str | Path | None = None,
    ) -> None:
        indexed: dict[str, DatasetRegistration] = {}
        for registration in registrations:
            if not isinstance(registration, DatasetRegistration):
                raise RegistryValidationError(
                    "Registry entries must be DatasetRegistration objects"
                )
            source_id = registration.source.source_id
            if source_id in indexed:
                raise RegistryValidationError(
                    f"Duplicate source_id: {source_id}"
                )
            indexed[source_id] = registration

        self._registrations = indexed
        self.registry_path = (
            Path(registry_path).expanduser().resolve()
            if registry_path is not None
            else None
        )

    def get_source(self, source_id: str) -> DatasetRegistration:
        """Return a source registration without exposing path identity."""
        if not isinstance(source_id, str) or not source_id.strip():
            raise RegistryValidationError("source_id must be a non-empty string")
        try:
            return self._registrations[source_id.strip()]
        except KeyError as exc:
            raise SourceNotFoundError(source_id) from exc

    def resolve_local_path(
        self,
        source_id: str,
        reference: str | None = None,
    ) -> Path:
        """Resolve a local reference relative to the registry file location."""
        registration = self.get_source(source_id)

        if reference is None:
            if len(registration.local_references) != 1:
                raise RegistryValidationError(
                    f"Source {source_id} has {len(registration.local_references)} "
                    "local references; specify one explicitly"
                )
            reference = registration.local_references[0]
        elif reference not in registration.local_references:
            raise RegistryValidationError(
                f"Local reference is not registered for source {source_id}: "
                f"{reference}"
            )

        path = Path(reference).expanduser()
        if path.is_absolute():
            return path.resolve()

        base_dir = (
            self.registry_path.parent
            if self.registry_path is not None
            else Path.cwd()
        )
        return (base_dir / path).resolve()

    def source_ids(self) -> tuple[str, ...]:
        """Return source identities in deterministic insertion order."""
        return tuple(self._registrations)

    def __len__(self) -> int:
        return len(self._registrations)


def _require_mapping(value: object, field_name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise RegistryValidationError(
            f"{field_name} must be a JSON object"
        )
    return value


def _require_text(mapping: Mapping[str, Any], field_name: str) -> str:
    value = mapping.get(field_name)
    if not isinstance(value, str) or not value.strip():
        raise RegistryValidationError(
            f"Missing required field: {field_name}"
        )
    return value.strip()


def _optional_text(mapping: Mapping[str, Any], field_name: str) -> str | None:
    value = mapping.get(field_name)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise RegistryValidationError(
            f"{field_name} must be a non-empty string or null"
        )
    return value.strip()


def _license_from_mapping(value: object) -> SourceLicense:
    if not isinstance(value, Mapping):
        raise RegistryValidationError(
            "Missing required field: license"
        )

    status_value = value.get("status")
    if status_value is None:
        raise RegistryValidationError(
            "Missing required field: license.status"
        )
    try:
        status = LicenseStatus(status_value)
    except (TypeError, ValueError) as exc:
        raise RegistryValidationError(
            f"Invalid license status: {status_value}"
        ) from exc

    redistribution_allowed = value.get("redistribution_allowed", False)
    if not isinstance(redistribution_allowed, bool):
        raise RegistryValidationError(
            "license.redistribution_allowed must be a boolean"
        )

    return SourceLicense(
        status=status,
        name=_optional_text(value, "name"),
        url=_optional_text(value, "url"),
        redistribution_allowed=redistribution_allowed,
        notes=_optional_text(value, "notes"),
    )


def _spatial_from_mapping(value: object) -> SpatialMetadata | None:
    if value is None:
        return None
    mapping = _require_mapping(value, "spatial")

    bounds_value = mapping.get("bounds")
    bounds = None
    if bounds_value is not None:
        if not isinstance(bounds_value, list) or len(bounds_value) != 4:
            raise RegistryValidationError(
                "spatial.bounds must be an array of four numbers"
            )
        if not all(
            isinstance(item, (int, float)) for item in bounds_value
        ):
            raise RegistryValidationError(
                "spatial.bounds must contain only numbers"
            )
        bounds = tuple(float(item) for item in bounds_value)

    resolution_value = mapping.get("resolution", [])
    if not isinstance(resolution_value, list):
        raise RegistryValidationError(
            "spatial.resolution must be an array"
        )
    if not all(
        isinstance(item, (int, float)) for item in resolution_value
    ):
        raise RegistryValidationError(
            "spatial.resolution must contain only numbers"
        )

    return SpatialMetadata(
        crs=_optional_text(mapping, "crs"),
        bounds=bounds,
        resolution=tuple(float(item) for item in resolution_value),
        width=mapping.get("width"),
        height=mapping.get("height"),
        band_count=mapping.get("band_count"),
    )


def _temporal_from_mapping(value: object) -> TemporalMetadata | None:
    if value is None:
        return None
    mapping = _require_mapping(value, "temporal")
    return TemporalMetadata(
        coverage_start=_optional_text(mapping, "coverage_start"),
        coverage_end=_optional_text(mapping, "coverage_end"),
        temporal_resolution=_optional_text(
            mapping, "temporal_resolution"
        ),
        timezone=_optional_text(mapping, "timezone"),
    )


def validate_registry_entry(
    entry: DatasetRegistration | Mapping[str, Any],
) -> DatasetRegistration:
    """Validate and normalize a registry entry."""
    if isinstance(entry, DatasetRegistration):
        return entry

    mapping = _require_mapping(entry, "Registry entry")

    source_value = mapping.get("source")
    if source_value is None:
        raise RegistryValidationError(
            "Missing required field: source"
        )
    source_mapping = _require_mapping(source_value, "source")

    try:
        source = DatasetSource(
            source_id=_require_text(source_mapping, "source_id"),
            name=_require_text(source_mapping, "name"),
            format=_require_text(source_mapping, "format"),
            license=_license_from_mapping(source_mapping.get("license")),
            organization=_optional_text(source_mapping, "organization"),
            reference_url=_optional_text(source_mapping, "reference_url"),
            citation=_optional_text(source_mapping, "citation"),
            spatial=_spatial_from_mapping(source_mapping.get("spatial")),
            temporal=_temporal_from_mapping(source_mapping.get("temporal")),
            known_limitations=tuple(
                limitation.strip()
                for limitation in source_mapping.get(
                    "known_limitations", []
                )
                if isinstance(limitation, str) and limitation.strip()
            ),
        )
    except ValueError as exc:
        if isinstance(exc, RegistryValidationError):
            raise
        raise RegistryValidationError(str(exc)) from exc

    local_references_value = mapping.get("local_references", [])
    if not isinstance(local_references_value, list):
        raise RegistryValidationError(
            "local_references must be an array"
        )
    if not all(
        isinstance(reference, str) and reference.strip()
        for reference in local_references_value
    ):
        raise RegistryValidationError(
            "local_references must contain only non-empty strings"
        )

    profile = mapping.get("validation_profile")
    if profile is not None and (
        not isinstance(profile, str) or not profile.strip()
    ):
        raise RegistryValidationError(
            "validation_profile must be a non-empty string or null"
        )

    return DatasetRegistration(
        source=source,
        local_references=tuple(
            reference.strip() for reference in local_references_value
        ),
        validation_profile=(
            profile.strip() if isinstance(profile, str) else None
        ),
    )


def load_registry(
    registry_path: str | Path,
    *,
    base_dir: str | Path | None = None,
) -> SourceRegistry:
    """Load and validate a JSON dataset registry."""
    path = Path(registry_path).expanduser()
    if not path.is_absolute():
        path = (
            (Path(base_dir).expanduser().resolve() / path)
            if base_dir is not None
            else path.resolve()
        )
    else:
        path = path.resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Registry not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        document = json.load(file)

    if not isinstance(document, Mapping):
        raise RegistryValidationError(
            "Registry document must be a JSON object"
        )

    entries = document.get("sources")
    if not isinstance(entries, list):
        raise RegistryValidationError(
            "Registry document must contain a sources array"
        )

    registrations = [
        validate_registry_entry(entry)
        for entry in entries
    ]
    return SourceRegistry(registrations, registry_path=path)
