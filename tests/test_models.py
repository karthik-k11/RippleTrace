import pytest

from rippletrace.models import (
    DatasetMetadata,
    DatasetSource,
    EvidenceClassification,
    LicenseStatus,
    SourceLicense,
    SpatialMetadata,
    TemporalMetadata,
    ValidationFinding,
    ValidationResult,
    ValidationSeverity,
    ValidationStatus,
)


def test_valid_models():
    license = SourceLicense(
        status=LicenseStatus.UNKNOWN,
        notes="License status requires verification.",
    )
    source = DatasetSource(
        source_id="TEST_SOURCE",
        name="Synthetic Source",
        format="CSV",
        license=license,
    )
    metadata = DatasetMetadata(
        format="CSV",
        file_name="synthetic.csv",
        size_bytes=100,
        row_count=2,
        columns=("station", "value"),
    )

    finding = ValidationFinding(
        rule_id="TEST_REQUIRED_FIELD",
        message="Required field is present.",
        severity=ValidationSeverity.INFO,
        evidence_classification=EvidenceClassification.OBSERVED,
        field_name="station",
    )
    result = ValidationResult(
        status=ValidationStatus.PASSED,
        findings=(finding,),
    )

    assert source.source_id == "TEST_SOURCE"
    assert metadata.row_count == 2
    assert result.status is ValidationStatus.PASSED
    assert result.findings[0].field_name == "station"


def test_invalid_required_model_fields():
    with pytest.raises(ValueError, match="source_id"):
        DatasetSource(
            source_id=" ",
            name="Synthetic Source",
            format="CSV",
            license=SourceLicense(status=LicenseStatus.UNKNOWN),
        )

    with pytest.raises(ValueError, match="file_name"):
        DatasetMetadata(
            format="CSV",
            file_name="",
            size_bytes=10,
        )

    with pytest.raises(ValueError, match="size_bytes"):
        DatasetMetadata(
            format="CSV",
            file_name="synthetic.csv",
            size_bytes=-1,
        )


def test_evidence_classifications_are_distinct():
    assert {
        EvidenceClassification.OBSERVED,
        EvidenceClassification.CORROBORATED,
        EvidenceClassification.INFERRED,
        EvidenceClassification.SIMULATED,
    } == set(EvidenceClassification)

    finding = ValidationFinding(
        rule_id="TEST_INFERRED",
        message="Synthetic inference.",
        severity=ValidationSeverity.WARNING,
        evidence_classification=EvidenceClassification.INFERRED,
    )

    assert (
        finding.evidence_classification
        is EvidenceClassification.INFERRED
    )


def test_unknown_license_never_allows_redistribution():
    with pytest.raises(ValueError, match="Redistribution"):
        SourceLicense(
            status=LicenseStatus.UNKNOWN,
            redistribution_allowed=True,
        )

    license = SourceLicense(status=LicenseStatus.UNKNOWN)
    assert license.status is LicenseStatus.UNKNOWN
    assert license.redistribution_allowed is False


def test_spatial_and_temporal_validation():
    spatial = SpatialMetadata(
        crs=None,
        bounds=(-180.0, -90.0, 180.0, 90.0),
        resolution=(0.25, 0.25),
        width=10,
        height=20,
        band_count=1,
    )
    temporal = TemporalMetadata(
        coverage_start="2018-08-01T00:00:00Z",
        coverage_end="2018-08-31T23:59:59Z",
        temporal_resolution="daily",
        timezone="UTC",
    )

    assert spatial.width == 10
    assert temporal.timezone == "UTC"

    with pytest.raises(ValueError, match="four values"):
        SpatialMetadata(bounds=(1.0, 2.0, 3.0,))

    with pytest.raises(ValueError, match="ISO 8601"):
        TemporalMetadata(coverage_start="August 2018")
