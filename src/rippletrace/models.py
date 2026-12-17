"""Typed models for RippleTrace dataset metadata and validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Iterable, Mapping


class EvidenceClassification(str, Enum):
    """The provenance level of an evidence assertion."""

    OBSERVED = "OBSERVED"
    CORROBORATED = "CORROBORATED"
    INFERRED = "INFERRED"
    SIMULATED = "SIMULATED"


class EvidenceTimeStatus(str, Enum):
    """How an evidence record's event time is represented by its source."""

    OBSERVED = "OBSERVED"
    NOT_RECORDED = "NOT_RECORDED"
    CONFLICTED = "CONFLICTED"
    INFERRED = "INFERRED"


class LicenseStatus(str, Enum):
    """The known redistributability status of a dataset source."""

    KNOWN = "KNOWN"
    UNKNOWN = "UNKNOWN"
    RESTRICTED = "RESTRICTED"
    VERIFICATION_REQUIRED = "VERIFICATION_REQUIRED"


class ValidationSeverity(str, Enum):
    """Severity of a validation finding."""

    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class ValidationStatus(str, Enum):
    """Overall status of a validation result."""

    PASSED = "PASSED"
    WARNING = "WARNING"
    FAILED = "FAILED"


def _require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


@dataclass(frozen=True)
class SourceLicense:
    """License and redistribution information for a source."""

    status: LicenseStatus
    name: str | None = None
    url: str | None = None
    redistribution_allowed: bool = False
    notes: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, LicenseStatus):
            try:
                object.__setattr__(self, "status", LicenseStatus(self.status))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid license status: {self.status}") from exc

        if self.status in {
            LicenseStatus.UNKNOWN,
            LicenseStatus.RESTRICTED,
            LicenseStatus.VERIFICATION_REQUIRED,
        }:
            if self.redistribution_allowed:
                raise ValueError(
                    "Redistribution cannot be allowed while license status is "
                    f"{self.status.value}"
                )

        if self.name is not None:
            object.__setattr__(self, "name", _require_text(self.name, "license name"))
        if self.url is not None:
            object.__setattr__(self, "url", _require_text(self.url, "license URL"))
        if self.notes is not None:
            object.__setattr__(self, "notes", self.notes.strip())


@dataclass(frozen=True)
class SpatialMetadata:
    """Spatial metadata reported by an actual source or inspection result."""

    crs: str | None = None
    bounds: tuple[float, float, float, float] | None = None
    resolution: tuple[float, ...] = ()
    width: int | None = None
    height: int | None = None
    band_count: int | None = None

    def __post_init__(self) -> None:
        if self.bounds is not None:
            if len(self.bounds) != 4:
                raise ValueError("Spatial bounds must contain exactly four values")
            if not all(
                isinstance(value, (int, float)) for value in self.bounds
            ):
                raise ValueError("Spatial bounds must contain numeric values")

        if any(value <= 0 for value in self.resolution):
            raise ValueError("Spatial resolution values must be positive")

        for value, field_name in (
            (self.width, "width"),
            (self.height, "height"),
            (self.band_count, "band_count"),
        ):
            if value is not None and (not isinstance(value, int) or value < 0):
                raise ValueError(f"{field_name} must be a non-negative integer")


@dataclass(frozen=True)
class TemporalMetadata:
    """Temporal metadata reported by an actual source or inspection result."""

    coverage_start: str | None = None
    coverage_end: str | None = None
    temporal_resolution: str | None = None
    timezone: str | None = None

    def __post_init__(self) -> None:
        for value, field_name in (
            (self.coverage_start, "coverage_start"),
            (self.coverage_end, "coverage_end"),
        ):
            if value is not None:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{field_name} must be a non-empty ISO string")
                try:
                    datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
                except ValueError as exc:
                    raise ValueError(
                        f"{field_name} must use ISO 8601 format"
                    ) from exc
                object.__setattr__(self, field_name, value.strip())

        for value, field_name in (
            (self.temporal_resolution, "temporal_resolution"),
            (self.timezone, "timezone"),
        ):
            if value is not None:
                object.__setattr__(
                    self, field_name, _require_text(value, field_name)
                )

        if (
            self.coverage_start is not None
            and self.coverage_end is not None
            and datetime.fromisoformat(
                self.coverage_start.replace("Z", "+00:00")
            )
            > datetime.fromisoformat(
                self.coverage_end.replace("Z", "+00:00")
            )
        ):
            raise ValueError("coverage_start cannot be after coverage_end")


@dataclass(frozen=True)
class DatasetSource:
    """Stable, platform-independent identity and provenance of a dataset source."""

    source_id: str
    name: str
    format: str
    license: SourceLicense
    organization: str | None = None
    reference_url: str | None = None
    citation: str | None = None
    spatial: SpatialMetadata | None = None
    temporal: TemporalMetadata | None = None
    known_limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "source_id", _require_text(self.source_id, "source_id")
        )
        object.__setattr__(self, "name", _require_text(self.name, "name"))
        object.__setattr__(self, "format", _require_text(self.format, "format"))

        if not isinstance(self.license, SourceLicense):
            raise ValueError("license must be a SourceLicense")

        for value, field_name in (
            (self.organization, "organization"),
            (self.reference_url, "reference_url"),
            (self.citation, "citation"),
        ):
            if value is not None:
                object.__setattr__(
                    self, field_name, _require_text(value, field_name)
                )

        normalized_limitations = tuple(
            _require_text(limitation, "known limitation")
            for limitation in self.known_limitations
        )
        object.__setattr__(self, "known_limitations", normalized_limitations)


@dataclass(frozen=True)
class DatasetMetadata:
    """Structural metadata for an inspected local dataset."""

    format: str
    file_name: str
    size_bytes: int
    spatial: SpatialMetadata | None = None
    temporal: TemporalMetadata | None = None
    row_count: int | None = None
    columns: tuple[str, ...] = ()
    variables: tuple[str, ...] = ()
    dimensions: tuple[tuple[str, int], ...] = ()
    band_count: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "format", _require_text(self.format, "format"))
        object.__setattr__(
            self, "file_name", _require_text(self.file_name, "file_name")
        )
        if not isinstance(self.size_bytes, int) or self.size_bytes < 0:
            raise ValueError("size_bytes must be a non-negative integer")
        if self.row_count is not None:
            if not isinstance(self.row_count, int) or self.row_count < 0:
                raise ValueError("row_count must be a non-negative integer")

        object.__setattr__(
            self,
            "columns",
            tuple(_require_text(column, "column") for column in self.columns),
        )
        object.__setattr__(
            self,
            "variables",
            tuple(
                _require_text(variable, "variable")
                for variable in self.variables
            ),
        )

        normalized_dimensions = []
        for name, size in self.dimensions:
            normalized_name = _require_text(name, "dimension name")
            if not isinstance(size, int) or size < 0:
                raise ValueError(
                    f"Dimension {normalized_name} must have a non-negative size"
                )
            normalized_dimensions.append((normalized_name, size))
        object.__setattr__(
            self, "dimensions", tuple(normalized_dimensions)
        )

        if self.band_count is not None:
            if not isinstance(self.band_count, int) or self.band_count < 0:
                raise ValueError("band_count must be a non-negative integer")


@dataclass(frozen=True)
class EvidenceRecord:
    """One source-backed record; it describes the source record, not a proven event.

    Coordinates are preserved in their source CRS, and ``raw_attributes`` retains
    source fields without assigning meanings or filling missing values.
    """

    evidence_id: str
    source_id: str
    source_file: str
    source_bundle_sha256: str
    source_record_number: int
    observation_type: str
    evidence_classification: EvidenceClassification
    event_time: str | None
    event_time_status: EvidenceTimeStatus
    x: float | None
    y: float | None
    z: float | None
    m: float | None
    coordinate_crs: str | None
    raw_attributes: Mapping[str, object]
    measurement_field: str | None = None
    measurement_value: object | None = None
    measurement_unit: str | None = None
    quality_flags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field_name in (
            "evidence_id",
            "source_id",
            "source_file",
            "observation_type",
        ):
            object.__setattr__(
                self, field_name, _require_text(getattr(self, field_name), field_name)
            )

        digest = _require_text(
            self.source_bundle_sha256, "source_bundle_sha256"
        ).casefold()
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ValueError("source_bundle_sha256 must be a SHA-256 hex digest")
        object.__setattr__(self, "source_bundle_sha256", digest)

        if not isinstance(self.source_record_number, int) or self.source_record_number < 1:
            raise ValueError("source_record_number must be a positive integer")

        if not isinstance(self.evidence_classification, EvidenceClassification):
            object.__setattr__(
                self,
                "evidence_classification",
                EvidenceClassification(self.evidence_classification),
            )
        if not isinstance(self.event_time_status, EvidenceTimeStatus):
            object.__setattr__(
                self, "event_time_status", EvidenceTimeStatus(self.event_time_status)
            )

        if self.event_time is not None:
            object.__setattr__(self, "event_time", _require_text(self.event_time, "event_time"))
            if self.event_time_status is EvidenceTimeStatus.NOT_RECORDED:
                raise ValueError("event_time cannot be set when status is NOT_RECORDED")
        elif self.event_time_status is EvidenceTimeStatus.OBSERVED:
            raise ValueError("event_time is required when status is OBSERVED")

        if (self.x is None) != (self.y is None):
            raise ValueError("x and y coordinates must both be present or both be absent")
        for coordinate_name in ("x", "y", "z", "m"):
            value = getattr(self, coordinate_name)
            if value is not None and not isinstance(value, (int, float)):
                raise ValueError(f"{coordinate_name} must be numeric or None")
        if self.coordinate_crs is not None:
            object.__setattr__(
                self, "coordinate_crs", _require_text(self.coordinate_crs, "coordinate_crs")
            )

        if not isinstance(self.raw_attributes, Mapping):
            raise ValueError("raw_attributes must be a mapping")
        object.__setattr__(self, "raw_attributes", dict(self.raw_attributes))
        if self.measurement_field is not None:
            object.__setattr__(
                self,
                "measurement_field",
                _require_text(self.measurement_field, "measurement_field"),
            )
        if self.measurement_unit is not None:
            object.__setattr__(
                self,
                "measurement_unit",
                _require_text(self.measurement_unit, "measurement_unit"),
            )
        object.__setattr__(
            self,
            "quality_flags",
            tuple(_require_text(flag, "quality flag") for flag in self.quality_flags),
        )


@dataclass(frozen=True)
class ValidationFinding:
    """A single validation result tied to an evidence classification."""

    rule_id: str
    message: str
    severity: ValidationSeverity
    evidence_classification: EvidenceClassification
    field_name: str | None = None
    observed_value: object | None = None
    expected_value: object | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "rule_id", _require_text(self.rule_id, "rule_id")
        )
        object.__setattr__(
            self, "message", _require_text(self.message, "message")
        )

        if not isinstance(self.severity, ValidationSeverity):
            try:
                object.__setattr__(
                    self, "severity", ValidationSeverity(self.severity)
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid validation severity: {self.severity}"
                ) from exc

        if not isinstance(
            self.evidence_classification, EvidenceClassification
        ):
            try:
                object.__setattr__(
                    self,
                    "evidence_classification",
                    EvidenceClassification(self.evidence_classification),
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    "Invalid evidence classification: "
                    f"{self.evidence_classification}"
                ) from exc

        if self.field_name is not None:
            object.__setattr__(
                self,
                "field_name",
                _require_text(self.field_name, "field_name"),
            )


@dataclass(frozen=True)
class ValidationResult:
    """Aggregate validation output."""

    status: ValidationStatus
    findings: tuple[ValidationFinding, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.status, ValidationStatus):
            try:
                object.__setattr__(
                    self, "status", ValidationStatus(self.status)
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid validation status: {self.status}"
                ) from exc

        normalized_findings = tuple(
            finding
            if isinstance(finding, ValidationFinding)
            else ValidationFinding(**dict(finding))
            for finding in self.findings
        )
        object.__setattr__(self, "findings", normalized_findings)
