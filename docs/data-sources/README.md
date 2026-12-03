# Validated Data Sources — Kerala Floods 2018

This document records local inspection results from the initial Kerala Floods 2018 pilot datasets.

Raw datasets are intentionally excluded from Git.

## 1. IMD Gridded Rainfall

**File:** `RF25_ind2018_rfp25.nc`

**Format:** NetCDF

**Variables and dimensions:**
- Variable: `RAINFALL`
- Dimensions: TIME (365), LATITUDE (129), LONGITUDE (135)
- Spatial resolution: 0.25 degrees
- Units: millimetres
- Temporal coverage: 1 January – 31 December 2018

**Initial Idukki-area inspection:**
- Approximate inspected grid cell: 9.75°N, 77.00°E
- August 2018 rainfall total: 1,152.8 mm
- Maximum daily rainfall at this cell: 203.49 mm on 9 August 2018

**Limitations:**
- These are gridded estimates, not individual rain-gauge observations.
- A single grid cell must not be treated as the rainfall total for Idukki district.
- Nearby grid cells show substantial spatial variation.
- Dataset licensing needs confirmation before redistribution.

## 2. CWC River Discharge

**File:** `river_discharge_manual_daily_cwc_kl_2001_2025.csv`

**Format:** CSV

**Total records:** 217,538

**Important fields:**
- Station
- State
- District
- River
- Latitude and Longitude
- Data Acquisition Time
- Manual Daily River Water Discharge (m3/sec)

**Idukki inspection — August 2018:**
- Station: VANDIPERIYAR
- River: Periyar
- Coordinates: 9.57333333°N, 77.09055556°E
- Records: 41
- Observed date range: 1–31 August 2018
- Maximum recorded value: 1,023 m3/sec on 16 August 2018

**Sampling observations:**
- Every calendar day in August has at least one observation.
- Most dates from 1–11 August have two readings.
- Dates from 12–31 August generally have one reading.
- No duplicate timestamps were found in the inspected Idukki subset.

**Limitations:**
- Sampling frequency is not uniform across the month.
- Daily coverage does not guarantee that the daily peak was captured.
- The meaning and measurement conventions of the field should be confirmed with the data provider.
- Dataset licensing requires further review.

## 3. Kerala 2018 Landslide Inventory

**Source:** University of Twente / DANS repository  
**DOI:** https://doi.org/10.17026/dans-x6c-y7x2  
**Licence:** CC BY 4.0  
**Format:** Shapefile  
**Coordinate reference system:** EPSG:4326

**Inspected records:** 4,728 landslide features.

**Geometry:** PointZ.

**Idukki subset:**
- Landslide records: 2,223
- Debris flows (DF): 679
- Surficial slides (SS): 1,421
- Rock falls (RF): 123
- Road impact records marked C: 593
- Road impact records marked D: 245
- Records with positive building impact: 557
- Sum of the Building_I field: 759

**Road impact definitions:**
- C: Landslide covers road.
- D: Landslide destroys road.
- N: No road impact.

**Important provenance details:**
- The inventory combines existing NRSC and GSI datasets with detailed image interpretation using Google Earth imagery.
- The dataset describes the 2018 monsoon period, with temporal coverage recorded as June to 26 August 2018.
- The inspected individual feature attributes do not provide an occurrence timestamp for each landslide.

**Limitations:**
- Individual landslide event times cannot be reconstructed from the inspected attributes alone.
- Point geometries should not be interpreted as landslide boundaries.
- The inventory's temporal coverage does not establish the exact occurrence time of every feature.
- The Building_I field represents impacted buildings, not necessarily unique building identities.

## Initial Research Implications

The three datasets provide complementary evidence:
- Rainfall provides gridded meteorological observations.
- River discharge provides station-based water-flow measurements.
- The landslide inventory provides spatial evidence of recorded slope failures and impacts.

They do not yet establish a verified causal chain between rainfall, river discharge, landslides, and infrastructure disruption.

Further validation is required for temporal alignment, spatial relationships, source reliability, and missing evidence.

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

**Raster metadata:**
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
- Valid pixel value: 1

**Validation limitations:**
- The original paper describes water and non-water classes but does not explicitly document the corresponding numeric TIFF values in the inspected material.
- The TIFF marks zero as NoData, so zero cannot automatically be interpreted as confirmed non-flooded land.
- Calculated areas from valid pixels do not exactly reproduce the paper's reported water areas.
- Pixel-class semantics and area calculations remain unverified.

**Current status:** Provisionally inspected; class interpretation pending verification.

Raw supplementary files are excluded from Git.
