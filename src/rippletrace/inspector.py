
"""Lightweight metadata inspection for RippleTrace research datasets."""

from pathlib import Path
from collections import Counter
import csv
import json
import struct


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


def inspect_shapefile(file_path: str | Path) -> dict:
    """Inspect basic Shapefile metadata without external geospatial libraries."""
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    shape_types = {
        0: "Null",
        1: "Point",
        3: "PolyLine",
        5: "Polygon",
        8: "MultiPoint",
        11: "PointZ",
        13: "PolyLineZ",
        15: "PolygonZ",
        18: "MultiPointZ",
        21: "PointM",
        23: "PolyLineM",
        25: "PolygonM",
        28: "MultiPointM",
        31: "MultiPatch",
    }

    with path.open("rb") as dataset:
        header = dataset.read(100)
        if len(header) != 100:
            raise ValueError("Shapefile header is incomplete.")

        file_code = struct.unpack_from(">i", header, 0)[0]
        if file_code != 9994:
            raise ValueError("Invalid Shapefile file code.")

        file_length_bytes = struct.unpack_from(">i", header, 24)[0] * 2
        version, shape_type = struct.unpack_from("<2i", header, 28)
        if version != 1000:
            raise ValueError(f"Unsupported Shapefile version: {version}")
        if file_length_bytes != path.stat().st_size:
            raise ValueError("Shapefile header length does not match file size.")

        bounds_values = struct.unpack_from("<4d", header, 36)
        feature_count = 0
        while dataset.tell() < file_length_bytes:
            record_header = dataset.read(8)
            if len(record_header) != 8:
                raise ValueError("Shapefile record header is incomplete.")
            _, content_length_words = struct.unpack(">2i", record_header)
            content_length_bytes = content_length_words * 2
            if content_length_bytes < 4:
                raise ValueError("Shapefile record has an invalid content length.")
            dataset.seek(content_length_bytes, 1)
            if dataset.tell() > file_length_bytes:
                raise ValueError("Shapefile record extends beyond the file length.")
            feature_count += 1

    dbf_path = path.with_suffix(".dbf")
    properties = []
    if dbf_path.is_file():
        with dbf_path.open("rb") as table:
            dbf_header = table.read(32)
            if len(dbf_header) == 32:
                header_length = struct.unpack_from("<H", dbf_header, 8)[0]
                while table.tell() + 32 <= header_length:
                    field = table.read(32)
                    if field[0] == 0x0D:
                        break
                    properties.append(field[:11].split(b"\0", 1)[0]
                                      .decode("ascii", errors="replace"))

    projection_path = path.with_suffix(".prj")
    projection = (
        projection_path.read_text(encoding="utf-8", errors="replace").strip()
        if projection_path.is_file()
        else None
    )

    return {
        "file_name": path.name,
        "format": "Shapefile",
        "size_bytes": path.stat().st_size,
        "feature_count": feature_count,
        "geometry_type": shape_types.get(shape_type, f"Unknown ({shape_type})"),
        "properties": properties,
        "crs_wkt": projection or None,
        "bounds": {
            "left": bounds_values[0],
            "bottom": bounds_values[1],
            "right": bounds_values[2],
            "top": bounds_values[3],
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

    if extension == ".shp":
        return inspect_shapefile(path)

    raise ValueError(f"Unsupported dataset format: {extension}")


def main() -> None:
    """Print dataset metadata as JSON."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Inspect a RippleTrace research dataset."
    )
    parser.add_argument(
        "file",
        help="Path to a CSV, NetCDF, GeoTIFF, or Shapefile (.shp)",
    )
    args = parser.parse_args()

    result = inspect_dataset(args.file)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
