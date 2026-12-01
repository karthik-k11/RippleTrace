"""Lightweight metadata inspection for RippleTrace research datasets."""

from pathlib import Path
import csv
import json


def inspect_csv(file_path: str | Path) -> dict:
    """Return basic structural information about a CSV file."""
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames or []
        row_count = sum(1 for _ in reader)

    return {
        "file_name": path.name,
        "format": "CSV",
        "size_bytes": path.stat().st_size,
        "columns": columns,
        "row_count": row_count,
    }


def inspect_netcdf(file_path: str | Path) -> dict:
    """Return basic structural information about a NetCDF file."""
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    try:
        import xarray as xr
    except ImportError as exc:
        raise RuntimeError(
            "NetCDF inspection requires xarray and a NetCDF backend."
        ) from exc

    with xr.open_dataset(path) as dataset:
        dimensions = {
            name: int(size)
            for name, size in dataset.sizes.items()
        }
        variables = list(dataset.data_vars)

        return {
            "file_name": path.name,
            "format": "NetCDF",
            "size_bytes": path.stat().st_size,
            "dimensions": dimensions,
            "variables": variables,
        }


def inspect_dataset(file_path: str | Path) -> dict:
    """Inspect a supported dataset based on its file extension."""
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".csv":
        return inspect_csv(path)

    if extension == ".nc":
        return inspect_netcdf(path)

    raise ValueError(f"Unsupported dataset format: {extension}")


def main() -> None:
    """Print dataset metadata as JSON."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Inspect a RippleTrace research dataset."
    )
    parser.add_argument("file", help="Path to a CSV or NetCDF file")
    args = parser.parse_args()

    result = inspect_dataset(args.file)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
