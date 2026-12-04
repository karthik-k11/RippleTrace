
# RippleTrace — Research Dataset Register

This document tracks datasets identified and inspected during the initial RippleTrace research phase.

Dataset inclusion does not imply that its contents, class semantics, or suitability for analysis have been fully validated.

## 1. IMD Gridded Rainfall Dataset

**Source:** India Meteorological Department (IMD)

**Format:** NetCDF

**Coverage:** Daily gridded rainfall, 2018.

**Initial research observations:**
- A grid cell near Idukki was selected for preliminary analysis.
- The estimated August 2018 rainfall total for the selected grid cell was 1,152.8 mm.
- The highest daily value was approximately 203.49 mm on 9 August 2018.

**Limitations:**
- Gridded rainfall is not equivalent to a local rain-gauge observation.
- The selected grid cell is an approximation of the study area.
- Spatial resolution and interpolation characteristics must be considered when interpreting rainfall.

**Current status:** Identified and preliminarily inspected.

## 2. Central Water Commission River Discharge Data

**Source:** Central Water Commission (CWC), National Water Data Portal.

**Format:** CSV

**Coverage:** River discharge observations, including August 2018.

**Initial research observations:**
- 217,538 records were identified in the inspected dataset.
- 41 observations were identified for the initial Idukki-area investigation at Vandiperiyar/Periyar.
- No missing calendar days were observed in that selected sequence.
- Observation intervals vary and should not automatically be treated as uniform.

**Limitations:**
- Station-level observations represent specific monitoring locations.
- Variable sampling frequency must be preserved during temporal analysis.
- Station coverage should not be assumed to represent the entire district.

**Current status:** Identified and preliminarily inspected.

## 3. Landslide Inventory Dataset

**Source:** Research dataset containing mapped landslide locations.

**Format:** Point-based geospatial data.

**Initial research observations:**
- 4,728 landslide points were identified.
- 2,223 points were associated with Idukki district.

**Limitations:**
- Event timestamps are not available in the inspected data.
- Spatial location alone cannot establish the timing or sequence of a landslide.
- The inventory should not be treated as a complete time-series record.

**Current status:** Identified and preliminarily inspected.

## 4. PLOS ONE Kerala Flood Inundation Dataset

**Paper:** Tiwari et al. (2020), Flood inundation mapping — Kerala 2018.

**DOI:** https://doi.org/10.1371/journal.pone.0237324

**Format:** GeoTIFF

**Method:** Sentinel-1 SAR imagery, Otsu automatic thresholding, and Google Earth Engine.

**Locally inspected files:**
- 9Aug2018.tif
- 21Aug2018.tif
- 28July2018.tif
- 5Jan2018.tif
- 14sept2018.tif

**Raster metadata from the inspected 9 August file:**
- CRS: EPSG:4326
- Dimensions: 11,925 × 18,003 pixels
- Bands: 1
- Pixel type: uint8
- NoData value: 0
- Geographic coverage: 76.1653–77.2365°E, 8.6886–10.3058°N

**Initial 9 August 2018 inspection:**
- Total pixels: 214,685,775
- Valid pixels: 10,443,032
- NoData pixels: 204,242,743
- Observed valid pixel value: 1

**Validation limitations:**
- The paper describes water and non-water classes, but the numeric TIFF class mapping has not yet been independently verified.
- Zero is marked as NoData and must not automatically be interpreted as confirmed non-flooded land.
- Preliminary area calculations do not exactly reproduce the paper's reported water areas.
- Pixel-class semantics and area calculations remain unverified.

**Current status:** Provisionally inspected; class interpretation pending verification.

## Dataset Handling Principles

- Preserve original source files.
- Do not modify raw datasets during inspection.
- Record source, format, coverage, and licensing information where available.
- Distinguish missing or NoData observations from measured values.
- Do not infer physical meaning from numeric values without source verification.
- Record assumptions and unresolved validation issues explicitly.

## Current Research Status

The datasets above are research inputs, not yet a fully harmonized analytical dataset.

Further work is required to validate temporal alignment, spatial coverage, data semantics, licensing, and suitability for studying infrastructure disruption propagation.