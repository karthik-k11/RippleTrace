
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
