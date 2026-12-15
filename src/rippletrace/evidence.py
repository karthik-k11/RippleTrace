"""Build a lossless, source-linked JSONL evidence ledger for vector sources."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime
from enum import Enum
import hashlib
import json
import math
from pathlib import Path
from typing import Iterator

from rippletrace.models import (
    EvidenceClassification,
    EvidenceRecord,
    EvidenceTimeStatus,
)

_SHAPEFILE_COMPONENTS = {".shp", ".shx", ".dbf", ".prj", ".cpg"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def shapefile_bundle_sha256(path: str | Path) -> str:
    """Hash the names and contents of the core files that make up a Shapefile."""
    shape_path = Path(path)
    components = sorted(
        (
            candidate
            for candidate in shape_path.parent.glob(f"{shape_path.stem}.*")
            if candidate.suffix.casefold() in _SHAPEFILE_COMPONENTS
        ),
        key=lambda candidate: candidate.suffix.casefold(),
    )
    required = {".shp", ".shx", ".dbf"}
    present = {component.suffix.casefold() for component in components}
    if not shape_path.is_file() or not required.issubset(present):
        missing = ", ".join(sorted(required - present))
        raise FileNotFoundError(
            f"Shapefile is missing or incomplete ({missing or shape_path})."
        )

    digest = hashlib.sha256()
    for component in components:
        digest.update(component.name.encode("utf-8"))
        digest.update(b"\0")
        with component.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        digest.update(b"\0")
    return digest.hexdigest()


def _json_value(value: object) -> object:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if hasattr(value, "item"):
        return value.item()
    raise TypeError(f"Unsupported evidence value type: {type(value).__name__}")


def _finite_coordinate(value: object) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def iter_shapefile_evidence(
    path: str | Path,
    *,
    source_id: str,
    event_time_field: str | None = None,
    coordinate_crs: str | None = None,
) -> Iterator[EvidenceRecord]:
    """Yield one evidence record per point, keeping source attributes unchanged.

    A time field is used only when the caller names it explicitly. No event dates
    are inferred from dataset coverage or nearby records.
    """
    try:
        import shapefile
    except ImportError as exc:
        raise RuntimeError(
            "Shapefile evidence export requires PyShp. "
            "Install it with: pip install rippletrace[geospatial]"
        ) from exc

    shape_path = Path(path)
    if not shape_path.is_file():
        raise FileNotFoundError(f"Shapefile not found: {shape_path}")

    bundle_digest = shapefile_bundle_sha256(shape_path)
    projection_path = shape_path.with_suffix(".prj")
    crs = coordinate_crs
    if crs is None and projection_path.is_file():
        crs = projection_path.read_text(encoding="utf-8", errors="replace").strip()
        crs = crs or None

    try:
        reader = shapefile.Reader(str(shape_path), encoding="utf-8")
    except UnicodeDecodeError:
        reader = shapefile.Reader(str(shape_path), encoding="latin1")

    field_names = [field[0] for field in reader.fields[1:]]
    selected_time_field = None
    if event_time_field is not None:
        selected_time_field = next(
            (name for name in field_names if name.casefold() == event_time_field.casefold()),
            None,
        )
        if selected_time_field is None:
            reader.close()
            raise ValueError(
                f"Event-time field {event_time_field!r} is not present in the Shapefile."
            )

    display_path = shape_path.as_posix()
    try:
        display_path = shape_path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        pass

    try:
        for record_number, shape_record in enumerate(reader.iterShapeRecords(), start=1):
            shape = shape_record.shape
            attributes = dict(zip(field_names, shape_record.record))
            x = y = z = m = None
            if shape.points:
                x, y = (_finite_coordinate(value) for value in shape.points[0][:2])
                if getattr(shape, "z", None):
                    z = _finite_coordinate(shape.z[0])
                if getattr(shape, "m", None):
                    m = _finite_coordinate(shape.m[0])

            flags: list[str] = []
            raw_time = attributes.get(selected_time_field) if selected_time_field else None
            if selected_time_field is None:
                time_value = None
                time_status = EvidenceTimeStatus.NOT_RECORDED
                flags.append("EVENT_TIME_FIELD_NOT_AVAILABLE")
            elif raw_time is None or not str(raw_time).strip():
                time_value = None
                time_status = EvidenceTimeStatus.NOT_RECORDED
                flags.append("EVENT_TIME_VALUE_MISSING")
            else:
                time_value = (
                    raw_time.isoformat()
                    if hasattr(raw_time, "isoformat")
                    else str(raw_time).strip()
                )
                time_status = EvidenceTimeStatus.OBSERVED

            if x is None or y is None:
                flags.append("COORDINATES_NOT_AVAILABLE")

            yield EvidenceRecord(
                evidence_id=f"{source_id}:{bundle_digest[:16]}:{record_number:06d}",
                source_id=source_id,
                source_file=display_path,
                source_bundle_sha256=bundle_digest,
                source_record_number=record_number,
                observation_type=f"spatial_inventory_feature:{reader.shapeTypeName}",
                evidence_classification=EvidenceClassification.OBSERVED,
                event_time=time_value,
                event_time_status=time_status,
                x=x,
                y=y,
                z=z,
                m=m,
                coordinate_crs=crs,
                raw_attributes=attributes,
                quality_flags=tuple(flags),
            )
    finally:
        reader.close()


def write_jsonl(records: Iterator[EvidenceRecord], output_path: str | Path) -> int:
    """Write evidence records as UTF-8 JSON Lines and return the row count."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with destination.open("w", encoding="utf-8", newline="\n") as output:
        for record in records:
            payload = asdict(record)
            payload["evidence_classification"] = record.evidence_classification.value
            payload["event_time_status"] = record.event_time_status.value
            output.write(
                json.dumps(
                    payload,
                    ensure_ascii=False,
                    allow_nan=False,
                    default=_json_value,
                )
                + "\n"
            )
            count += 1
    return count


def main() -> int:
    """Export a source-linked point inventory as an evidence ledger."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Export a point Shapefile to a provenance-preserving JSONL ledger."
    )
    parser.add_argument("--input", required=True, help="Input .shp file")
    parser.add_argument("--source-id", required=True, help="Registered dataset source ID")
    parser.add_argument("--output", required=True, help="Output JSONL path")
    parser.add_argument(
        "--event-time-field",
        help="Use this exact source field as event time; no field is guessed.",
    )
    parser.add_argument(
        "--crs",
        help="Override the CRS read from the companion .prj file.",
    )
    args = parser.parse_args()

    rows = write_jsonl(
        iter_shapefile_evidence(
            args.input,
            source_id=args.source_id,
            event_time_field=args.event_time_field,
            coordinate_crs=args.crs,
        ),
        args.output,
    )
    print(json.dumps({"output": args.output, "record_count": rows}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
