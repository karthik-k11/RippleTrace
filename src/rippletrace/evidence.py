"""Build a lossless, source-linked JSONL evidence ledger for vector sources."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime
from enum import Enum
import hashlib
import json
import math
import csv
import calendar
from collections import Counter
from pathlib import Path
import re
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


def file_sha256(path: str | Path) -> str:
    """Hash one source file using bounded memory."""
    return _sha256(Path(path))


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


def iter_chirps_wide_csv_evidence(
    path: str | Path,
    *,
    source_id: str,
    time_field: str = "system:time_start",
) -> Iterator[EvidenceRecord]:
    """Yield one daily rainfall observation for each named location column.

    CSV strings remain unchanged in ``raw_attributes`` and ``measurement_value``.
    Location names are retained, while coordinates remain absent because the CSV
    does not contain them.
    """
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    source_digest = file_sha256(csv_path)
    display_path = csv_path.as_posix()
    try:
        display_path = csv_path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        pass

    with csv_path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        selected_time_field = next(
            (name for name in fields if name.casefold() == time_field.casefold()),
            None,
        )
        if selected_time_field is None:
            raise ValueError(f"Time field {time_field!r} is missing from {csv_path.name}.")

        measurement_fields = [name for name in fields if name != selected_time_field]
        for record_number, row in enumerate(reader, start=1):
            raw_time = row.get(selected_time_field)
            if raw_time is None or not raw_time.strip():
                event_time = None
                time_status = EvidenceTimeStatus.NOT_RECORDED
                time_flags = ("OBSERVATION_TIME_MISSING",)
            else:
                event_time = raw_time
                time_status = EvidenceTimeStatus.OBSERVED
                time_flags = ()

            for field_name in measurement_fields:
                yield EvidenceRecord(
                    evidence_id=(
                        f"{source_id}:{source_digest[:16]}:{record_number:06d}:{field_name}"
                    ),
                    source_id=source_id,
                    source_file=display_path,
                    source_bundle_sha256=source_digest,
                    source_record_number=record_number,
                    observation_type=f"daily_rainfall_sample:{field_name}",
                    evidence_classification=EvidenceClassification.OBSERVED,
                    event_time=event_time,
                    event_time_status=time_status,
                    x=None,
                    y=None,
                    z=None,
                    m=None,
                    coordinate_crs=None,
                    raw_attributes=dict(row),
                    measurement_field=field_name,
                    measurement_value=row.get(field_name),
                    quality_flags=(
                        *time_flags,
                        "LOCATION_COORDINATES_NOT_PROVIDED",
                        "UNIT_NOT_DECLARED_IN_CSV",
                    ),
                )


def _column_name(fieldnames: list[str], requested: str) -> str | None:
    return next(
        (name for name in fieldnames if name.strip().casefold() == requested.casefold()),
        None,
    )


def iter_cwc_discharge_csv_evidence(
    path: str | Path,
    *,
    source_id: str,
    station_field: str = "Station",
    time_field: str = "Data Acquisition Time",
    value_field: str = "Manual Daily River Water Discharge (m3/sec)",
    latitude_field: str = "Latitude",
    longitude_field: str = "Longitude",
) -> Iterator[EvidenceRecord]:
    """Yield every CWC discharge row and flag repeated/conflicting station times."""
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    digest = file_sha256(csv_path)
    display_path = csv_path.as_posix()
    try:
        display_path = csv_path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        pass

    # First pass identifies duplicate groups so every row in a conflicting group
    # receives the same quality flag, while the output still preserves each row.
    group_counts: dict[tuple[str, str], int] = {}
    group_values: dict[tuple[str, str], set[str]] = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        station_name = _column_name(fields, station_field)
        time_name = _column_name(fields, time_field)
        value_name = _column_name(fields, value_field)
        if not station_name or not time_name or not value_name:
            raise ValueError(
                "CWC CSV must include station, acquisition-time, and discharge-value fields."
            )
        for row in reader:
            station = (row.get(station_name) or "").strip()
            observed_time = (row.get(time_name) or "").strip()
            if not station or not observed_time:
                continue
            key = (station, observed_time)
            group_counts[key] = group_counts.get(key, 0) + 1
            group_values.setdefault(key, set()).add((row.get(value_name) or "").strip())

    repeated_groups = {
        key for key, count in group_counts.items() if count > 1
    }
    conflicting_groups = {
        key for key in repeated_groups if len(group_values[key]) > 1
    }

    with csv_path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        station_name = _column_name(fields, station_field)
        time_name = _column_name(fields, time_field)
        value_name = _column_name(fields, value_field)
        latitude_name = _column_name(fields, latitude_field)
        longitude_name = _column_name(fields, longitude_field)

        for record_number, row in enumerate(reader, start=1):
            station = (row.get(station_name) or "").strip()
            raw_time = (row.get(time_name) or "").strip()
            value = row.get(value_name)
            flags: list[str] = []
            group = (station, raw_time)
            if group in repeated_groups:
                flags.append("REPEATED_STATION_TIMESTAMP")
            if group in conflicting_groups:
                flags.append("CONFLICTING_DISCHARGE_FOR_STATION_TIMESTAMP")

            if not raw_time:
                time_status = EvidenceTimeStatus.NOT_RECORDED
                flags.append("OBSERVATION_TIME_MISSING")
            else:
                time_status = EvidenceTimeStatus.OBSERVED

            x = _finite_coordinate(row.get(longitude_name)) if longitude_name else None
            y = _finite_coordinate(row.get(latitude_name)) if latitude_name else None
            if x is None or y is None:
                flags.append("STATION_COORDINATES_NOT_PROVIDED")

            yield EvidenceRecord(
                evidence_id=f"{source_id}:{digest[:16]}:{record_number:06d}",
                source_id=source_id,
                source_file=display_path,
                source_bundle_sha256=digest,
                source_record_number=record_number,
                observation_type=f"river_discharge_observation:{station or 'UNKNOWN_STATION'}",
                evidence_classification=EvidenceClassification.OBSERVED,
                event_time=raw_time or None,
                event_time_status=time_status,
                x=x,
                y=y,
                z=None,
                m=None,
                coordinate_crs="EPSG:4326" if x is not None and y is not None else None,
                raw_attributes=dict(row),
                measurement_field=value_name,
                measurement_value=value,
                measurement_unit="m3/sec",
                quality_flags=tuple(flags),
            )


def _date_from_raster_name(path: Path) -> str | None:
    match = re.fullmatch(r"(\d{1,2})[_-]?([A-Za-z]+)[_-]?(\d{4})", path.stem)
    if not match:
        return None
    day, month_name, year = match.groups()
    normalized_month = month_name.casefold()
    if normalized_month == "sept":
        normalized_month = "sep"
    months = {
        name.casefold(): index
        for index, name in enumerate(calendar.month_name)
        if name
    }
    months.update(
        {
            name.casefold(): index
            for index, name in enumerate(calendar.month_abbr)
            if name
        }
    )
    month = months.get(normalized_month)
    if month is None:
        return None
    try:
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def iter_geotiff_scene_evidence(
    path: str | Path,
    *,
    source_id: str,
    water_value: int = 1,
) -> Iterator[EvidenceRecord]:
    """Yield one source-linked scene record per GeoTIFF in a file or folder.

    The source class code is recorded as supplied. Value 1 is marked as a
    provisional mapped-water interpretation; NoData is represented as unknown.
    Pixel counts are computed block-by-block to bound memory use.
    """
    try:
        import numpy as np
        import rasterio
    except ImportError as exc:
        raise RuntimeError(
            "GeoTIFF evidence export requires Rasterio and NumPy. "
            "Install them with: pip install rippletrace[geospatial]"
        ) from exc

    source_path = Path(path)
    if not source_path.exists():
        raise FileNotFoundError(f"GeoTIFF source not found: {source_path}")
    raster_paths = (
        [source_path]
        if source_path.is_file()
        else sorted(
            (
                item
                for item in source_path.rglob("*")
                if item.suffix.casefold() in {".tif", ".tiff"}
            ),
            key=lambda item: item.as_posix().casefold(),
        )
    )
    if not raster_paths:
        raise FileNotFoundError(f"No GeoTIFF files found under {source_path}")

    for record_number, raster_path in enumerate(raster_paths, start=1):
        digest = file_sha256(raster_path)
        display_path = raster_path.as_posix()
        try:
            display_path = raster_path.resolve().relative_to(Path.cwd().resolve()).as_posix()
        except ValueError:
            pass

        with rasterio.open(raster_path) as dataset:
            counts: Counter[str] = Counter()
            valid_pixel_count = 0
            for _, window in dataset.block_windows(1):
                block = dataset.read(1, window=window, masked=True)
                values = block.compressed()
                valid_pixel_count += int(values.size)
                if values.size:
                    unique, pixel_counts = np.unique(values, return_counts=True)
                    for value, count in zip(unique, pixel_counts):
                        key = str(value.item() if hasattr(value, "item") else value)
                        counts[key] += int(count)

            event_date = _date_from_raster_name(raster_path)
            flags = [
                "CLASS_1_MEANS_MAPPED_WATER_PROVISIONALLY",
                "NODATA_IS_UNKNOWN_NOT_DRY_LAND",
            ]
            time_status = EvidenceTimeStatus.INFERRED
            if event_date is None:
                time_status = EvidenceTimeStatus.NOT_RECORDED
                flags.append("SCENE_DATE_NOT_RECOGNIZED_IN_FILENAME")
            else:
                flags.append("SCENE_DATE_DERIVED_FROM_FILENAME")

            metadata = {
                "raster_name": raster_path.name,
                "crs": str(dataset.crs) if dataset.crs else None,
                "bounds": [
                    dataset.bounds.left,
                    dataset.bounds.bottom,
                    dataset.bounds.right,
                    dataset.bounds.top,
                ],
                "width": dataset.width,
                "height": dataset.height,
                "resolution": list(dataset.res),
                "band_count": dataset.count,
                "nodata_value": dataset.nodata,
                "valid_pixel_count": valid_pixel_count,
                "valid_pixel_value_counts": dict(sorted(counts.items())),
                "provisional_class_interpretation": {
                    str(water_value): "mapped water mask; numeric export code undocumented"
                },
            }

            yield EvidenceRecord(
                evidence_id=f"{source_id}:{digest[:16]}:scene:{record_number:03d}",
                source_id=source_id,
                source_file=display_path,
                source_bundle_sha256=digest,
                source_record_number=record_number,
                observation_type="satellite_flood_map_scene",
                evidence_classification=EvidenceClassification.OBSERVED,
                event_time=event_date,
                event_time_status=time_status,
                x=None,
                y=None,
                z=None,
                m=None,
                coordinate_crs=str(dataset.crs) if dataset.crs else None,
                raw_attributes=metadata,
                measurement_field=f"valid_pixel_count_value_{water_value}",
                measurement_value=counts.get(str(water_value), 0),
                measurement_unit="pixels",
                quality_flags=tuple(flags),
            )


def iter_imd_rainfall_evidence(
    path: str | Path,
    *,
    source_id: str,
    bbox: tuple[float, float, float, float],
    variable: str = "RAINFALL",
    time_coordinate: str = "TIME",
    latitude_coordinate: str = "LATITUDE",
    longitude_coordinate: str = "LONGITUDE",
) -> Iterator[EvidenceRecord]:
    """Yield daily IMD rainfall by grid cell inside a supplied lon/lat box.

    The box is a sampling filter, not an administrative boundary. It should be
    recorded with the output and replaced by a validated study-area geometry for
    precise district summaries.
    """
    try:
        import numpy as np
        import xarray as xr
    except ImportError as exc:
        raise RuntimeError(
            "NetCDF evidence export requires xarray and a NetCDF backend."
        ) from exc

    netcdf_path = Path(path)
    if not netcdf_path.is_file():
        raise FileNotFoundError(f"NetCDF file not found: {netcdf_path}")
    if len(bbox) != 4:
        raise ValueError("bbox must be (west, south, east, north)")
    west, south, east, north = map(float, bbox)
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("bbox must be valid longitude/latitude bounds")

    digest = file_sha256(netcdf_path)
    display_path = netcdf_path.as_posix()
    try:
        display_path = netcdf_path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        pass

    with xr.open_dataset(netcdf_path, decode_times=True) as dataset:
        for name in (variable, time_coordinate, latitude_coordinate, longitude_coordinate):
            if name not in dataset and name not in dataset.coords:
                raise ValueError(f"NetCDF is missing required variable or coordinate {name!r}.")
        rainfall = dataset[variable].transpose(
            time_coordinate, latitude_coordinate, longitude_coordinate
        )
        times = dataset[time_coordinate].values
        latitudes = np.asarray(dataset[latitude_coordinate].values, dtype=float)
        longitudes = np.asarray(dataset[longitude_coordinate].values, dtype=float)
        latitude_indices = np.flatnonzero((latitudes >= south) & (latitudes <= north))
        longitude_indices = np.flatnonzero((longitudes >= west) & (longitudes <= east))
        if not len(latitude_indices) or not len(longitude_indices):
            raise ValueError("bbox contains no IMD grid-cell centers")

        selected = rainfall.isel(
            {
                latitude_coordinate: latitude_indices,
                longitude_coordinate: longitude_indices,
            }
        ).to_numpy()
        units = rainfall.attrs.get("units")
        if units is not None:
            units = str(units)

        record_number = 0
        for time_index, raw_time in enumerate(times):
            timestamp = np.datetime_as_string(np.datetime64(raw_time), unit="D")
            for local_y, latitude_index in enumerate(latitude_indices):
                for local_x, longitude_index in enumerate(longitude_indices):
                    record_number += 1
                    raw_value = selected[time_index, local_y, local_x]
                    flags = ["APPROXIMATE_BBOX_NOT_ADMINISTRATIVE_BOUNDARY"]
                    if units is None:
                        flags.append("RAINFALL_UNIT_NOT_DECLARED_IN_NETCDF")
                    if not np.isfinite(raw_value):
                        measurement_value = None
                        flags.append("RAINFALL_VALUE_MISSING_IN_SOURCE")
                    else:
                        measurement_value = float(raw_value)

                    latitude = float(latitudes[latitude_index])
                    longitude = float(longitudes[longitude_index])
                    yield EvidenceRecord(
                        evidence_id=f"{source_id}:{digest[:16]}:{record_number:06d}",
                        source_id=source_id,
                        source_file=display_path,
                        source_bundle_sha256=digest,
                        source_record_number=record_number,
                        observation_type="daily_gridded_rainfall",
                        evidence_classification=EvidenceClassification.OBSERVED,
                        event_time=timestamp,
                        event_time_status=EvidenceTimeStatus.OBSERVED,
                        x=longitude,
                        y=latitude,
                        z=None,
                        m=None,
                        coordinate_crs="EPSG:4326 coordinate axes; no grid_mapping declared",
                        raw_attributes={
                            "time_index": time_index,
                            "grid_row_index": int(latitude_index),
                            "grid_column_index": int(longitude_index),
                            "latitude": latitude,
                            "longitude": longitude,
                            "variable": variable,
                            "bbox_west_south_east_north": [west, south, east, north],
                        },
                        measurement_field=variable,
                        measurement_value=measurement_value,
                        measurement_unit=units,
                        quality_flags=tuple(flags),
                    )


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
        description="Export supported research observations to a provenance-preserving JSONL ledger."
    )
    parser.add_argument("--input", required=True, help="Input dataset file")
    parser.add_argument("--source-id", required=True, help="Registered dataset source ID")
    parser.add_argument("--output", required=True, help="Output JSONL path")
    parser.add_argument(
        "--format",
        choices=(
            "shapefile",
            "chirps-wide-csv",
            "cwc-discharge-csv",
            "geotiff-scenes",
            "imd-netcdf",
        ),
        default="shapefile",
        help="Input record layout (default: shapefile).",
    )
    parser.add_argument(
        "--event-time-field",
        help="Use this exact source field as event time; no field is guessed.",
    )
    parser.add_argument(
        "--crs",
        help="Override the CRS read from the companion .prj file.",
    )
    parser.add_argument(
        "--bbox",
        help="Required for imd-netcdf: west,south,east,north in longitude/latitude degrees.",
    )
    args = parser.parse_args()

    if args.format == "shapefile":
        records = iter_shapefile_evidence(
            args.input,
            source_id=args.source_id,
            event_time_field=args.event_time_field,
            coordinate_crs=args.crs,
        )
    elif args.format == "chirps-wide-csv":
        records = iter_chirps_wide_csv_evidence(
            args.input,
            source_id=args.source_id,
        )
    elif args.format == "cwc-discharge-csv":
        records = iter_cwc_discharge_csv_evidence(
            args.input,
            source_id=args.source_id,
        )
    elif args.format == "geotiff-scenes":
        records = iter_geotiff_scene_evidence(
            args.input,
            source_id=args.source_id,
        )
    else:
        if not args.bbox:
            parser.error("--bbox is required with --format imd-netcdf")
        try:
            bbox = tuple(float(value.strip()) for value in args.bbox.split(","))
        except ValueError:
            parser.error("--bbox must contain four comma-separated numbers")
        if len(bbox) != 4:
            parser.error("--bbox must contain four comma-separated numbers")
        records = iter_imd_rainfall_evidence(
            args.input,
            source_id=args.source_id,
            bbox=bbox,
        )
    rows = write_jsonl(records, args.output)
    print(json.dumps({"output": args.output, "record_count": rows}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
