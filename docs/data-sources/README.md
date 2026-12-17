
# RippleTrace — Research Dataset Register

This document tracks datasets identified and inspected during the initial RippleTrace research phase.

Dataset inclusion does not imply that its contents, class semantics, or suitability for analysis have been fully validated.

## 1. IMD Gridded Rainfall Dataset

**Source:** India Meteorological Department (IMD)

**Format:** NetCDF

**Coverage:** Daily gridded rainfall, 2018.

**Local file:** `data/raw/source_archive/RF25_ind2018_rfp25.nc`

**Verified structure:** 365 daily records; `RAINFALL` values in mm; 129 latitude by 135 longitude cells. Coordinate centers span 6.5–38.5°N and 66.5–100°E at 0.25° spacing.

**Initial research observations:**
- A grid cell near Idukki was selected for preliminary analysis.
- The estimated August 2018 rainfall total for the selected grid cell was 1,152.8 mm.
- The highest daily value was approximately 203.49 mm on 9 August 2018.

**Limitations:**
- Gridded rainfall is not equivalent to a local rain-gauge observation.
- The selected grid cell is an approximation of the study area.
- Spatial resolution and interpolation characteristics must be considered when interpreting rainfall.

**Current status:** File structure and units verified; suitable as an input to the cautious local prototype. License and scientific interpretation limits remain documented.

## 2. Central Water Commission River Discharge Data

**Source:** Central Water Commission (CWC), National Water Data Portal.

**Format:** CSV

**Coverage:** River discharge observations, including August 2018.

**Initial research observations:**
- The file contains 217,538 records from 40 Kerala stations, dated 2001–2025.
- Idukki is represented by Manakkad and Vandiperiyar. Vandiperiyar has 568 records in 2018, with irregular intervals.
- The file contains 3,314 station/timestamp groups with repeated records; 3,242 groups have differing discharge values. Preserve these records and resolve them before calculating time series; do not silently deduplicate.

**Limitations:**
- Station-level observations represent specific monitoring locations.
- Variable sampling frequency must be preserved during temporal analysis.
- Station coverage should not be assumed to represent the entire district.

**Current status:** File and station coverage verified. Do not aggregate or deduplicate the conflicting repeated readings until their source meaning is understood.

## 3. Landslide Inventory Dataset

**Source:** DANS / University of Twente, DOI `10.17026/dans-x6c-y7x2`.

**Format:** Point-based geospatial data.

**Dataset-level temporal coverage:** June through 26 August 2018; this is not a date for each point.

**License:** The included DANS metadata identifies CC BY 4.0. Retain attribution when reusing or sharing the dataset.

**Initial research observations:**
- 4,728 landslide points were identified.
- 2,223 points were associated with Idukki district.
- The Shapefile is PointZ in geographic WGS84 coordinates. It has source flags (`NRSC`, `GSI`, `New`) and descriptive fields, but no per-point event date.
- The source dataset describes the 2018 monsoon inventory at the dataset level; that coverage is not a timestamp for each point.

**Limitations:**
- Event timestamps are not available in the inspected data.
- Spatial location alone cannot establish the timing or sequence of a landslide.
- The inventory should not be treated as a complete time-series record.
- An official GSI report documents 10 dated Idukki sites. Nearby inventory points are only candidate matches: distances and attributes do not establish identity. The report itself has conflicting date statements for Kallarkutty II and Cheruthoni. Do not attach those dates to inventory points without further evidence. ([GSI report hosted by KSDMA](https://sdma.kerala.gov.in/wp-content/uploads/2020/08/Landslide-Study.pdf))
- Kallarkutty illustrates the ambiguity: a nearby GSI-flagged record mentions a road closure but is about 160 m from the report coordinate, has different dimensions (45 × 17 m versus 8 × 9 m), and names a different road. For Kallarkutty II, the nearest inventory point is about 104 m away and has different attributes; another nearby record explicitly refers to an earlier 2015 incidence. Neither date has been transferred to the inventory.

**Current status:** Geometry, fields, and provenance package inspected; suitable for location-based exploration only, not per-event timing.

## 4. PLOS ONE Kerala Flood Inundation Dataset

**Paper:** Tiwari et al. (2020), Flood inundation mapping — Kerala 2018.

**DOI:** https://doi.org/10.1371/journal.pone.0237324

**Format:** GeoTIFF

**Method:** Sentinel-1 SAR imagery, Otsu automatic thresholding, and Google Earth Engine.

**Locally inspected files:**
- 11 GeoTIFFs in the supplied flood-data folder, dated April 2018 through September 2018 and August 2015 through August 2017.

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
- The paper describes a water/non-water classification but does not state the numeric TIFF code for each class. ([Tiwari et al., 2020](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0237324))
- All 11 supplied rasters have `NoData = 0` and contain only valid pixel value `1`. The user also checked all 11 in QGIS: mapped red pixels identify as `1`, while white background identifies as NoData.
- For this supplied product, treat valid `1` pixels as the paper's mapped-water mask (a well-supported interpretation, though the export coding is not explicitly documented). Treat `0`/NoData as unknown, never as confirmed dry land. A water mask is not automatically proof of floodwater at every date; keep the observation date and event context attached.
- The TIFFs use both EPSG:4326 and EPSG:32642, so align/reproject them before pixel-by-pixel comparison or area calculation.
- The 11 TIFFs are duplicated byte-for-byte in the extracted `plos_kerala_flood` and `pone.0237324.s001` folders. Keep the archive and use one canonical extracted copy for processing.
- The supplied flood-data folder contains the TIFF maps but no classification/export script; the supplied R script is for rainfall analysis. The paper reports water-inundation areas of 109,147.67 ha (9 August) and 105,967.76 ha (21 August), which is supporting context but does not independently establish the TIFF value coding. ([Table 2](https://doi.org/10.1371/journal.pone.0237324.t002))
- A targeted search of the paper, its supporting files, and public code results did not locate the raster export code or an explicit numeric class legend. Author/source clarification would be needed for a definitive class-code confirmation.
- Preliminary value-1 area calculations do not exactly reproduce all published water-area figures; area interpretation remains provisional.
- The paper reports 94.3% and 94.1% overall accuracy for 9 and 21 August in its abstract, but 94.73% and 94.71% in its results section. Preserve both until clarified. ([Tiwari et al., 2020](https://doi.org/10.1371/journal.pone.0237324))

**Current status:** Usable for exploratory mapped-water overlays with the interpretation and NoData rules above. Exact numerical class coding remains undocumented by the paper, but this no longer blocks a cautious prototype.

## 5. CHIRPS Rainfall Samples in the PLOS ONE Supplement

**Source:** Tiwari et al. (2020) supplementary files; CHIRPS rainfall sampled at six named Kerala locations.

**Local file:** `data/raw/source_archive/plos_kerala_flood/Data for submission/Climate data analysis/kerala_point_flood.csv`

**Format and coverage:** CSV with 3,286 daily rows from 1 January 2010 through 30 December 2018 and six location columns: Edanad, Aranmula, Chengannur, Kureepuzha, Pandanad, and Ranni. The accompanying R script labels rainfall in millimetres and plots June–September totals.

**Limitations:** The CSV has no coordinate columns or units in its header. Preserve its dates and location names; verify point coordinates and units before spatial linkage or quantitative comparison. Its accompanying R script uses a machine-specific Windows path, so it is not directly reproducible as supplied.

**Current status:** Structure and date coverage verified; location coordinates and explicit units remain to be documented.

## Source Archive Notes

- The archive contains both original packages (`kerala_flood_supplementary.7z` and `doi-10.17026-dans-x6c-y7x2.zip`) and extracted copies. The flood TIFF collection appears twice with byte-identical files.
- `data/raw/source_archive/validate_rasters.py` points to a different, machine-specific directory and is not a portable project validation command.
- Keep source archives unchanged. The registry points to the canonical extracted files used for local inspection.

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
