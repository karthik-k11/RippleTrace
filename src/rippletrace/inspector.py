
"""Lightweight metadata inspection for RippleTrace research datasets."""

from pathlib import Path
from collections import Counter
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


def inspect_geotiff(file_path: str | Path) -> dict:
    """Inspect GeoTIFF metadata and count valid pixel classes."""
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    try:
        import rasterio
    except ImportError as exc:
        raise RuntimeError(
            "GeoTIFF inspection requires Rasterio. "
            "Install it with: pip install rippletrace[geospatial]"
        ) from exc

    pixel_counts = Counter()

    with rasterio.open(path) as dataset:
        if dataset.count < 1:
            raise ValueError("GeoTIFF contains no raster bands.")

        total_pixels = dataset.width * dataset.height
        valid_pixels = 0

        # Read one block at a time to avoid loading large rasters into memory.
        for _, window in dataset.block_windows(1):
            block = dataset.read(1, window=window, masked=True)
            values = block.compressed()

            valid_pixels += int(values.size)
            pixel_counts.update(
                (value.item() if hasattr(value, "item") else value)
                for value in values
            )

        return {
            "file_name": path.name,
            "format": "GeoTIFF",
            "size_bytes": path.stat().st_size,
            "crs": str(dataset.crs) if dataset.crs else None,
            "width": dataset.width,
            "height": dataset.height,
            "band_count": dataset.count,
            "bounds": {
                "left": dataset.bounds.left,
                "bottom": dataset.bounds.bottom,
                "right": dataset.bounds.right,
                "top": dataset.bounds.top,
            },
            "resolution": list(dataset.res),
            "nodata_value": dataset.nodata,
            "total_pixel_count": total_pixels,
            "valid_pixel_count": valid_pixels,
            "nodata_pixel_count": total_pixels - valid_pixels,
            "pixel_value_counts": {
                str(value): count
                for value, count in sorted(pixel_counts.items())
            },
        }


def inspect_dataset(file_path: str | Path) -> dict:
    """Inspect a supported dataset based on its file extension."""
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".csv":
        return inspect_csv(path)

    if extension == ".nc":
        return inspect_netcdf(path)

    if extension in {".tif", ".tiff"}:
        return inspect_geotiff(path)

    raise ValueError(f"Unsupported dataset format: {extension}")


def main() -> None:
    """Print dataset metadata as JSON."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Inspect a RippleTrace research dataset."
    )
    parser.add_argument("file", help="Path to a CSV, NetCDF, or GeoTIFF file")
    args = parser.parse_args()

    result = inspect_dataset(args.file)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()