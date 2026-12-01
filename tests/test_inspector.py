import csv

import pytest

from rippletrace.inspector import inspect_csv, inspect_dataset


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
