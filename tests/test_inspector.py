
import csv

import numpy as np
import pytest
import rasterio
import struct
from rasterio.transform import from_origin

from rippletrace.inspector import (
    inspect_csv,
    inspect_dataset,
    inspect_geotiff,
)


def test_inspect_csv_returns_metadata(tmp_path):
    dataset = tmp_path / "sample.csv"

    with dataset.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["station", "discharge"])
        writer.writerow(["Station A", "120.5"])
        writer.writerow(["Station B", "150.2"])

    result = inspect_csv(dataset)

    assert result["file_name"] == "sample.csv"
    assert result["format"] == "CSV"
    assert result["row_count"] == 2
    assert result["columns"] == ["station", "discharge"]


def test_missing_file_raises_error():
    with pytest.raises(FileNotFoundError):
        inspect_csv("missing_dataset.csv")


def test_unsupported_format_raises_error(tmp_path):
    dataset = tmp_path / "sample.txt"
    dataset.write_text("sample data", encoding="utf-8")

    with pytest.raises(ValueError):
        inspect_dataset(dataset)


def test_inspect_geotiff_returns_metadata_and_pixel_counts(tmp_path):
    dataset = tmp_path / "sample.tif"

    data = np.array([
        [1, 1, 0],
        [2, 0, 2],
    ], dtype=np.uint8)

    with rasterio.open(
        dataset,
        "w",
        driver="GTiff",
        height=2,
        width=3,
        count=1,
        dtype=data.dtype,
        crs="EPSG:4326",
        transform=from_origin(76.0, 10.0, 0.01, 0.01),
        nodata=0,
    ) as dst:
        dst.write(data, 1)

    result = inspect_geotiff(dataset)

    assert result["format"] == "GeoTIFF"
    assert result["crs"] == "EPSG:4326"
    assert result["width"] == 3
    assert result["height"] == 2
    assert result["total_pixel_count"] == 6
    assert result["valid_pixel_count"] == 4
    assert result["nodata_pixel_count"] == 2
    assert result["pixel_value_counts"] == {"1": 2, "2": 2}


def test_inspect_dataset_supports_tiff_extension(tmp_path):
    dataset = tmp_path / "sample.tiff"

    data = np.array([[1]], dtype=np.uint8)

    with rasterio.open(
        dataset,
        "w",
        driver="GTiff",
        height=1,
        width=1,
        count=1,
        dtype=data.dtype,
    ) as dst:
        dst.write(data, 1)

    result = inspect_dataset(dataset)

    assert result["format"] == "GeoTIFF"


def test_inspect_dataset_supports_shapefile_extension(tmp_path):
    dataset = tmp_path / "sample.shp"
    record = struct.pack(">2i", 1, 10) + struct.pack("<i2d", 1, 77.0, 9.5)
    header = bytearray(100)
    struct.pack_into(">i", header, 0, 9994)
    struct.pack_into(">i", header, 24, (100 + len(record)) // 2)
    struct.pack_into("<2i", header, 28, 1000, 1)
    struct.pack_into("<4d", header, 36, 77.0, 9.5, 77.0, 9.5)
    dataset.write_bytes(header + record)

    dbf = bytearray(65)
    dbf[0] = 0x03
    struct.pack_into("<I", dbf, 4, 1)
    struct.pack_into("<H", dbf, 8, 65)
    dbf[32:43] = b"name\0\0\0\0\0\0\0"
    dbf[43] = ord("C")
    dbf[64] = 0x0D
    dataset.with_suffix(".dbf").write_bytes(dbf)
    dataset.with_suffix(".prj").write_text("LOCAL TEST CRS", encoding="utf-8")

    result = inspect_dataset(dataset)

    assert result["format"] == "Shapefile"
    assert result["feature_count"] == 1
    assert result["geometry_type"] == "Point"
    assert result["properties"] == ["name"]
    assert result["crs_wkt"] == "LOCAL TEST CRS"
