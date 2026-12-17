"""Build a date index across source ledgers without asserting causal links."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime
import json
import math
from pathlib import Path
from typing import Any


def _parse_event_time(value: object) -> tuple[str | None, str | None]:
    """Return calendar date and normalized instant where the source has a time."""
    if value is None or not str(value).strip():
        return None, None
    text = str(value).strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return parsed.date().isoformat(), parsed.isoformat()
    except ValueError:
        pass
    for fmt in ("%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M", "%d-%m-%Y"):
        try:
            parsed = datetime.strptime(text, fmt)
            return parsed.date().isoformat(), parsed.isoformat()
        except ValueError:
            continue
    try:
        return date.fromisoformat(text).isoformat(), None
    except ValueError:
        return None, None


def _measurement_number(value: object) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _new_group(ledger_name: str) -> dict[str, Any]:
    return {
        "ledger": ledger_name,
        "evidence_count": 0,
        "time_status_counts": Counter(),
        "measurement_fields": Counter(),
        "measurement_units": Counter(),
        "quality_flag_counts": Counter(),
        "locations": set(),
        "numeric_values": [],
        "sum_values": [],
        "normalized_instants": [],
        "evidence_id_samples": [],
    }


def _summarize_group(source_id: str, group: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {
        "source_id": source_id,
        "ledger": group["ledger"],
        "evidence_count": group["evidence_count"],
        "time_status_counts": dict(sorted(group["time_status_counts"].items())),
        "measurement_fields": dict(sorted(group["measurement_fields"].items())),
        "measurement_units": dict(sorted(group["measurement_units"].items())),
        "quality_flag_counts": dict(sorted(group["quality_flag_counts"].items())),
        "unique_location_count": len(group["locations"]),
        "evidence_id_samples": group["evidence_id_samples"],
        "evidence_id_samples_truncated": group["evidence_count"] > 3,
    }
    if group["normalized_instants"]:
        instants = sorted(group["normalized_instants"])
        result["source_time_start"] = instants[0]
        result["source_time_end"] = instants[-1]

    numeric_values = group["numeric_values"]
    if numeric_values:
        result["numeric_value_summary"] = {
            "count": len(numeric_values),
            "min": min(numeric_values),
            "max": max(numeric_values),
            "mean": sum(numeric_values) / len(numeric_values),
            "meaning": "descriptive values within this source/date group; not cross-source combined",
        }
    if group["sum_values"]:
        result["sum_value"] = sum(group["sum_values"])
        result["sum_value_meaning"] = "sum of source measurements within this date group"
    if source_id == "CWC_KERALA_RIVER_DISCHARGE":
        result["discharge_aggregation"] = "not calculated; inspect source rows individually"
    return result


def build_daily_evidence_index(
    ledgers: list[str | Path],
    output_path: str | Path,
) -> tuple[Path, Path, dict[str, Any]]:
    """Index dated evidence by calendar day; retain per-source summaries.

    Exact locations are not spatially joined. The index only places evidence on
    the same calendar day; the source ledgers remain the record of raw values.
    """
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    date_groups: dict[str, dict[str, dict[str, Any]]] = {}
    source_counts: Counter[str] = Counter()
    source_undated: Counter[str] = Counter()
    source_status_counts: dict[str, Counter[str]] = {}
    global_quality_flags: Counter[str] = Counter()
    parse_failures: Counter[str] = Counter()
    total_records = 0

    for ledger_value in ledgers:
        ledger = Path(ledger_value)
        if not ledger.is_file():
            raise FileNotFoundError(f"Evidence ledger not found: {ledger}")
        with ledger.open("r", encoding="utf-8") as source:
            for line_number, line in enumerate(source, start=1):
                if not line.strip():
                    continue
                record = json.loads(line)
                total_records += 1
                source_id = str(record["source_id"])
                source_counts[source_id] += 1
                status = str(record.get("event_time_status", "UNKNOWN"))
                source_status_counts.setdefault(source_id, Counter())[status] += 1
                for flag in record.get("quality_flags", []):
                    global_quality_flags[str(flag)] += 1

                calendar_day, normalized_instant = _parse_event_time(
                    record.get("event_time")
                )
                if calendar_day is None:
                    source_undated[source_id] += 1
                    parse_failures[source_id] += 1
                    continue

                groups_for_day = date_groups.setdefault(calendar_day, {})
                group = groups_for_day.setdefault(
                    source_id, _new_group(ledger.name)
                )
                group["evidence_count"] += 1
                group["time_status_counts"][status] += 1
                field_name = record.get("measurement_field")
                unit = record.get("measurement_unit")
                if field_name:
                    group["measurement_fields"][str(field_name)] += 1
                if unit:
                    group["measurement_units"][str(unit)] += 1
                for flag in record.get("quality_flags", []):
                    group["quality_flag_counts"][str(flag)] += 1

                x, y = record.get("x"), record.get("y")
                if x is not None and y is not None:
                    group["locations"].add((float(x), float(y)))
                if normalized_instant is not None:
                    group["normalized_instants"].append(normalized_instant)

                numeric_value = _measurement_number(record.get("measurement_value"))
                if numeric_value is not None:
                    if source_id == "PLOS_ONE_KERALA_FLOOD_RASTER_2018":
                        group["sum_values"].append(numeric_value)
                    elif source_id != "CWC_KERALA_RIVER_DISCHARGE":
                        group["numeric_values"].append(numeric_value)

                samples = group["evidence_id_samples"]
                if len(samples) < 3:
                    samples.append(record.get("evidence_id"))

    with destination.open("w", encoding="utf-8", newline="\n") as output:
        for calendar_day in sorted(date_groups):
            source_groups = date_groups[calendar_day]
            payload = {
                "date": calendar_day,
                "alignment_basis": "calendar date only",
                "spatial_linking": "not performed",
                "causal_linking": "not asserted",
                "sources": [
                    _summarize_group(source_id, source_groups[source_id])
                    for source_id in sorted(source_groups)
                ],
            }
            output.write(
                json.dumps(payload, ensure_ascii=False, allow_nan=False) + "\n"
            )

    all_dates = sorted(date_groups)
    summary = {
        "schema_version": "rippletrace.daily-evidence-index.v1",
        "index_path": destination.as_posix(),
        "alignment_basis": "calendar date only",
        "spatial_linking": "not performed",
        "causal_linking": "not asserted",
        "total_evidence_records": total_records,
        "dated_evidence_records": sum(source_counts.values()) - sum(source_undated.values()),
        "undated_or_unparseable_records_by_source": dict(sorted(source_undated.items())),
        "date_parse_failures_by_source": dict(sorted(parse_failures.items())),
        "date_count": len(all_dates),
        "date_start": all_dates[0] if all_dates else None,
        "date_end": all_dates[-1] if all_dates else None,
        "source_record_counts": dict(sorted(source_counts.items())),
        "source_time_status_counts": {
            source_id: dict(sorted(counts.items()))
            for source_id, counts in sorted(source_status_counts.items())
        },
        "quality_flag_counts": dict(sorted(global_quality_flags.items())),
        "input_ledgers": [Path(path).as_posix() for path in ledgers],
    }
    summary_path = destination.with_suffix(".summary.json")
    summary_path.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return destination, summary_path, summary


def main() -> int:
    """Build a date-only index over source evidence ledgers."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Index evidence ledgers by calendar day without causal joins."
    )
    parser.add_argument("--input", action="append", required=True, help="JSONL ledger; repeat for each input")
    parser.add_argument("--output", required=True, help="Output daily index JSONL")
    args = parser.parse_args()
    index_path, summary_path, summary = build_daily_evidence_index(
        args.input, args.output
    )
    print(
        json.dumps(
            {
                "index": index_path.as_posix(),
                "summary": summary_path.as_posix(),
                "date_count": summary["date_count"],
                "total_evidence_records": summary["total_evidence_records"],
                "undated_records": summary["undated_or_unparseable_records_by_source"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
