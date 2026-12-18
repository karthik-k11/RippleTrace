"""Create a cautious station-centered, date-aligned evidence view."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
import json
import math
from pathlib import Path
from typing import Any

from rippletrace.evidence_view import _parse_event_time


def _distance_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Great-circle distance between two longitude/latitude points."""
    radius_km = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    value = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    return radius_km * 2 * math.asin(math.sqrt(value))


def _load_jsonl(path: str | Path):
    with Path(path).open("r", encoding="utf-8") as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def _sample_raster(path: Path, longitude: float, latitude: float) -> tuple[object, str | None]:
    import rasterio
    from rasterio.warp import transform

    with rasterio.open(path) as dataset:
        xs, ys = transform("EPSG:4326", dataset.crs, [longitude], [latitude])
        sample = next(dataset.sample([(xs[0], ys[0])], masked=True))[0]
        if bool(getattr(sample, "mask", False)):
            return None, "RASTER_PIXEL_NODATA_UNKNOWN"
        value = sample.item() if hasattr(sample, "item") else sample
        if dataset.nodata is not None and value == dataset.nodata:
            return None, "RASTER_PIXEL_NODATA_UNKNOWN"
        return value, None


def build_station_evidence_view(
    *,
    cwc_ledger: str | Path,
    imd_ledger: str | Path,
    flood_scene_ledger: str | Path,
    flood_raster_directory: str | Path,
    output_path: str | Path,
    station: str,
    date_start: str,
    date_end: str,
) -> tuple[Path, Path, dict[str, Any]]:
    """Join each selected CWC row to exact-day nearest-grid rainfall and map pixels.

    The CWC source row is the anchor. Rainfall is matched by exact calendar day
    to the nearest IMD grid-cell center. Flood pixels are sampled only when a
    source map has the same date. Every link method and distance is written out.
    """
    try:
        import rasterio  # noqa: F401 - fail before reading ledgers if unavailable
    except ImportError as exc:
        raise RuntimeError("Station evidence linking requires Rasterio.") from exc

    start_day = date.fromisoformat(date_start)
    end_day = date.fromisoformat(date_end)
    if start_day > end_day:
        raise ValueError("date_start cannot be after date_end")

    rainfall_by_day_cell: dict[tuple[str, float, float], dict[str, object]] = {}
    grid_cells: set[tuple[float, float]] = set()
    for record in _load_jsonl(imd_ledger):
        day = record.get("event_time")
        if not day:
            continue
        cell = (float(record["x"]), float(record["y"]))
        grid_cells.add(cell)
        rainfall_by_day_cell[(day, *cell)] = record
    if not grid_cells:
        raise ValueError("IMD ledger has no dated grid-cell records")

    scenes_by_day: dict[str, dict[str, object]] = {}
    scene_directory = Path(flood_raster_directory)
    raster_by_name = {
        item.name: item
        for item in scene_directory.rglob("*")
        if item.suffix.casefold() in {".tif", ".tiff"}
    }
    for record in _load_jsonl(flood_scene_ledger):
        day = record.get("event_time")
        if day:
            # The archive contains duplicate copies of scenes; retain one link
            # per date while preserving its source-ledger evidence ID.
            scenes_by_day.setdefault(day, record)

    selected_station = station.strip().casefold()
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    conflict_rows = 0
    rainfall_matches = 0
    flood_sample_counts: dict[str, int] = {}
    time_alignment_counts: dict[str, int] = {}
    distances: list[float] = []
    station_coordinates: tuple[float, float] | None = None

    with output.open("w", encoding="utf-8", newline="\n") as destination:
        for record in _load_jsonl(cwc_ledger):
            raw_attributes = record.get("raw_attributes", {})
            record_station = str(raw_attributes.get("Station", ""))
            if record_station.casefold() != selected_station:
                continue
            day_text, normalized_instant = _parse_event_time(record.get("event_time"))
            if not day_text:
                continue
            day_value = date.fromisoformat(day_text)
            if day_value < start_day or day_value > end_day:
                continue

            longitude = float(record["x"])
            latitude = float(record["y"])
            cwc_datetime = (
                datetime.fromisoformat(normalized_instant)
                if normalized_instant is not None else None
            )
            rainfall_window_end = datetime.combine(day_value, time(8, 30))
            rainfall_window_start = rainfall_window_end - timedelta(days=1)
            rainfall_end_offset_minutes = (
                (cwc_datetime.replace(tzinfo=None) - rainfall_window_end).total_seconds() / 60
                if cwc_datetime is not None else None
            )
            station_coordinates = (longitude, latitude)
            nearest_cell = min(
                grid_cells,
                key=lambda cell: _distance_km(longitude, latitude, cell[0], cell[1]),
            )
            distance = _distance_km(
                longitude, latitude, nearest_cell[0], nearest_cell[1]
            )
            distances.append(distance)
            rainfall = rainfall_by_day_cell.get((day_text, *nearest_cell))
            if rainfall is not None:
                rainfall_matches += 1

            flags = list(record.get("quality_flags", []))
            if rainfall is None:
                flags.append("NO_IMD_RECORD_FOR_MATCHED_DAY")
            flags.append("IMD_LINK_NEAREST_GRID_CELL_EXACT_CALENDAR_DAY")
            if rainfall_end_offset_minutes == 0:
                time_flag = "CWC_TIME_MATCHES_IMD_DAILY_WINDOW_END"
            elif rainfall_end_offset_minutes is not None and rainfall_end_offset_minutes < 0:
                time_flag = "CWC_TIME_PRECEDES_IMD_DAILY_WINDOW_END"
            elif rainfall_end_offset_minutes is not None:
                time_flag = "CWC_TIME_FOLLOWS_IMD_DAILY_WINDOW_END"
            else:
                time_flag = "CWC_TIME_UNAVAILABLE"
            flags.append(time_flag)
            time_alignment_counts[time_flag] = time_alignment_counts.get(time_flag, 0) + 1

            flood_record = scenes_by_day.get(day_text)
            sampled_value = None
            sample_flag = "NO_FLOOD_MAP_FOR_MATCHED_DAY"
            if flood_record is not None:
                raster_name = flood_record.get("raw_attributes", {}).get("raster_name")
                raster_path = raster_by_name.get(str(raster_name))
                if raster_path is not None:
                    sampled_value, nodata_flag = _sample_raster(
                        raster_path, longitude, latitude
                    )
                    sample_flag = nodata_flag or "FLOOD_MAP_PIXEL_SAMPLED_AT_STATION"
                    flood_sample_counts[sample_flag] = flood_sample_counts.get(sample_flag, 0) + 1
                else:
                    sample_flag = "FLOOD_RASTER_FILE_NOT_FOUND"
            flags.append(sample_flag)
            if "CONFLICTING_DISCHARGE_FOR_STATION_TIMESTAMP" in flags:
                conflict_rows += 1

            payload = {
                "schema_version": "rippletrace.station-evidence-link.v1",
                "date": day_text,
                "source_time": record.get("event_time"),
                "source_time_normalized": normalized_instant,
                "station": record_station,
                "station_longitude": longitude,
                "station_latitude": latitude,
                "cwc_evidence_id": record.get("evidence_id"),
                "discharge_value_raw": record.get("measurement_value"),
                "discharge_unit": record.get("measurement_unit"),
                "cwc_quality_flags": record.get("quality_flags", []),
                "imd_match": {
                    "evidence_id": rainfall.get("evidence_id") if rainfall else None,
                    "method": "nearest grid-cell center; exact calendar day",
                    "grid_longitude": nearest_cell[0],
                    "grid_latitude": nearest_cell[1],
                    "distance_km": distance,
                    "rainfall_value": rainfall.get("measurement_value") if rainfall else None,
                    "rainfall_unit": rainfall.get("measurement_unit") if rainfall else None,
                    "quality_flags": rainfall.get("quality_flags", []) if rainfall else [],
                },
                "rainfall_time_alignment": {
                    "rainfall_date_label": day_text,
                    "rainfall_window_start_local_clock": rainfall_window_start.isoformat(),
                    "rainfall_window_end_local_clock": rainfall_window_end.isoformat(),
                    "cwc_minus_rainfall_window_end_minutes": rainfall_end_offset_minutes,
                    "timezone_status": "source CWC timestamp contains no timezone; IST clock-time assumption used for comparison",
                    "note": "IMD daily rainfall is the previous 24-hour accumulation ending at 08:30 IST on its date label; no sub-daily rainfall is available.",
                },
                "flood_map_match": {
                    "evidence_id": flood_record.get("evidence_id") if flood_record else None,
                    "method": "sample source raster at station coordinate on matching map date",
                    "raster_name": flood_record.get("raw_attributes", {}).get("raster_name") if flood_record else None,
                    "pixel_value": sampled_value,
                    "interpretation": (
                        "provisional mapped-water mask" if sampled_value == 1 else
                        "unknown/NoData" if sampled_value is None else
                        "source class value; interpretation unconfirmed"
                    ),
                },
                "link_quality_flags": flags,
                "causation_asserted": False,
            }
            destination.write(
                json.dumps(payload, ensure_ascii=False, allow_nan=False) + "\n"
            )
            count += 1

    summary = {
        "schema_version": "rippletrace.station-evidence-link-summary.v1",
        "station": station,
        "date_start": date_start,
        "date_end": date_end,
        "record_count": count,
        "conflicting_discharge_rows_preserved": conflict_rows,
        "same_day_imd_matches": rainfall_matches,
        "rainfall_window_alignment_counts": time_alignment_counts,
        "nearest_imd_grid_cell": (
            {
                "longitude": nearest_cell[0],
                "latitude": nearest_cell[1],
                "distance_km": distances[0] if distances else None,
            }
            if count else None
        ),
        "distance_km_range": [min(distances), max(distances)] if distances else None,
        "station_coordinates": (
            {"longitude": station_coordinates[0], "latitude": station_coordinates[1]}
            if station_coordinates else None
        ),
        "same_day_flood_pixel_sample_outcomes": flood_sample_counts,
        "interpretation": "date and nearest-cell evidence links only; causation is not asserted",
        "output": output.as_posix(),
    }
    summary_path = output.with_suffix(".summary.json")
    summary_path.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return output, summary_path, summary


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Link one river station to same-day nearest-grid and flood-map evidence."
    )
    parser.add_argument("--cwc-ledger", required=True)
    parser.add_argument("--imd-ledger", required=True)
    parser.add_argument("--flood-scene-ledger", required=True)
    parser.add_argument("--flood-raster-directory", required=True)
    parser.add_argument("--station", required=True)
    parser.add_argument("--date-start", required=True)
    parser.add_argument("--date-end", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output, summary_path, summary = build_station_evidence_view(
        cwc_ledger=args.cwc_ledger,
        imd_ledger=args.imd_ledger,
        flood_scene_ledger=args.flood_scene_ledger,
        flood_raster_directory=args.flood_raster_directory,
        output_path=args.output,
        station=args.station,
        date_start=args.date_start,
        date_end=args.date_end,
    )
    print(
        json.dumps(
            {"output": output.as_posix(), "summary": summary_path.as_posix(), **summary},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
