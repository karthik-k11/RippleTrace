
# RippleTrace

**Evidence-Driven Infrastructure Disruption Intelligence Platform**

RippleTrace is a research and engineering project focused on understanding how infrastructure disruptions develop, spread, and affect connected systems.

The project explores how multi-source, time-aware, and geospatial datasets can be brought together to study disruption events while preserving data provenance, uncertainty, and reproducibility.

## Project Objectives

- Ingest and inspect heterogeneous infrastructure datasets.
- Explore relationships between weather, hydrology, and infrastructure disruptions.
- Preserve source provenance and dataset limitations.
- Support temporal and geospatial analysis.
- Build reproducible workflows for investigating disruption events.
- Explore event replay and disruption propagation analysis.

## Initial Research Focus

The initial research focuses on the **August 2018 Kerala floods**, with Idukki district as an initial area of interest.

Research datasets include:

- Central Water Commission river discharge observations.
- India Meteorological Department gridded rainfall data.
- Landslide inventory data.
- Kerala flood inundation raster datasets.

Dataset suitability, temporal coverage, spatial coverage, and interpretation limitations are documented separately.

## Dataset Inspection

RippleTrace includes an initial dataset inspection utility supporting:

- CSV structural inspection.
- NetCDF dimensions and variable inspection.
- GeoTIFF metadata inspection.
- Shapefile feature, geometry, property, and projection metadata inspection.
- Coordinate reference system, bounds, and spatial resolution.
- NoData and valid pixel counts.
- Pixel-value distribution for raster datasets.

GeoTIFF inspection uses Rasterio and reads raster data block-by-block to reduce memory usage.

### Installation

Install the project with its optional geospatial dependencies:

```bash
pip install -e ".[geospatial,netcdf]"
```

For development and testing:

```bash
pip install -e ".[geospatial,netcdf,dev]"
```

### Usage

Inspect a CSV dataset:

```bash
python -m rippletrace.inspector path/to/dataset.csv
```

Inspect a NetCDF dataset:

```bash
python -m rippletrace.inspector path/to/dataset.nc
```

Inspect a GeoTIFF dataset:

```bash
python -m rippletrace.inspector path/to/dataset.tif
```

Inspect a Shapefile dataset:

```bash
python -m rippletrace.inspector path/to/dataset.shp
```

### Create an ingestion manifest

The ingestion command discovers files registered in the dataset registry, records
SHA-256 hashes, inspects supported formats, and writes a JSON manifest. It does
not change source files.

```bash
python -m rippletrace.ingestion
```

By default, the command uses `config/dataset_registry.example.json` and writes
the manifest under `artifacts/manifests/`. Use `--registry` or `--output` to
choose other paths.

The utility outputs dataset metadata in JSON format.

### Create a source-linked evidence ledger

The first evidence-ledger adapter exports each landslide inventory feature as a
JSON Lines record. It preserves source attributes and PointZ coordinates, records
a hash of the Shapefile component bundle, and marks the event date as unavailable.
It does not add dates or change the source data.

```bash
python -m rippletrace.evidence \
  --input "data/raw/source_archive/landslide_inventory/Kerela landslide.shp" \
  --source-id KERALA_LANDSLIDE_INVENTORY_2018 \
  --output artifacts/evidence/landslide_inventory.jsonl
```

The generated ledger is a local derived file under the ignored `artifacts/`
directory. Each row can be traced to a source feature by its source bundle hash
and one-based record number.

The six-location CHIRPS CSV can be exported as one record per date and location:

```bash
python -m rippletrace.evidence \
  --format chirps-wide-csv \
  --input "data/raw/source_archive/plos_kerala_flood/Data for submission/Climate data analysis/kerala_point_flood.csv" \
  --source-id CHIRPS_KERALA_POINT_RAINFALL_2010_2018 \
  --output artifacts/evidence/chirps_point_rainfall.jsonl
```

The CSV values remain text as supplied. The ledger flags missing coordinates and
units in the CSV instead of inventing them.

The CWC station file can also be exported with its source rows and repeated
timestamps preserved:

```bash
python -m rippletrace.evidence \
  --format cwc-discharge-csv \
  --input data/raw/source_archive/river_discharge_manual_daily_cwc_kl_2001_2025.csv \
  --source-id CWC_KERALA_RIVER_DISCHARGE \
  --output artifacts/evidence/cwc_river_discharge.jsonl
```

The adapter flags rows from repeated station and timestamp groups, and marks
groups with differing values. It does not choose a preferred discharge reading.

Each flood GeoTIFF can be recorded as a scene-level evidence entry. The adapter
reads pixels in blocks, records the date encoded in the filename, CRS, map bounds,
valid pixel counts, and NoData value:

```bash
python -m rippletrace.evidence \
  --format geotiff-scenes \
  --input "data/raw/source_archive/plos_kerala_flood/Data for submission/Flood data analysis" \
  --source-id PLOS_ONE_KERALA_FLOOD_RASTER_2018 \
  --output artifacts/evidence/flood_raster_scenes.jsonl
```

Scene dates are marked as derived from filenames. Value 1 is recorded as a
provisional mapped-water interpretation, and NoData remains unknown.

### Current Limitations

- Pixel values are reported without assuming their real-world meaning.
- NoData pixels are distinguished from valid pixels.
- Raster inspection does not yet perform flood classification, area estimation, or spatial overlays.
- Dataset-specific class semantics require independent source verification.

## Project Structure

```text
RippleTrace/
├── docs/
│   ├── data-sources/
│   │   └── README.md
│   └── research/
│       ├── problem-and-scope.md
│       └── research-status.md
├── src/
│   └── rippletrace/
│       ├── __init__.py
│       ├── evidence.py
│       └── inspector.py
├── tests/
│   └── test_inspector.py
├── .gitignore
├── .python-version
├── pyproject.toml
└── README.md
```

## Development Status

The project is in its initial research and development stage.

Current implementation includes:

- Initial dataset inspection utility.
- Source-linked evidence records and a Shapefile-to-JSONL ledger adapter.
- CSV metadata inspection.
- NetCDF metadata inspection.
- GeoTIFF metadata and pixel-value inspection.
- Automated tests for supported inspection workflows.
- Initial documentation of research datasets and limitations.

Further development will be guided by dataset validation and research findings.

## Research Principles

RippleTrace follows these principles:

1. **Evidence first:** conclusions must be supported by verifiable sources.
2. **Provenance:** retain information about where datasets originate.
3. **Uncertainty:** distinguish confirmed facts from assumptions and unresolved questions.
4. **Reproducibility:** make data inspection and analysis repeatable.
5. **Responsible interpretation:** never assign real-world meaning to data values without validation.

## Data and Licensing

Research datasets remain in their original source locations and are not committed to this repository.

Dataset-specific source references, licensing information, and validation notes are maintained in:

`docs/data-sources/README.md`
