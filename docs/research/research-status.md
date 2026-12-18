# Research Status

## Current Phase

Phase 3 — Evidence ingestion and provenance prototype.

Phase 2 is closed for the initial local data inventory and structural audit. This does **not** mean every dataset is ready for quantitative analysis. The unresolved findings below must travel with the data and constrain later claims.

## Completed

- [x] Selected Kerala Floods, August 2018, as the initial pilot event.
- [x] Selected Idukki as the initial geographic focus.
- [x] Inspected IMD 2018 gridded rainfall NetCDF.
- [x] Verified IMD NetCDF structure: 2018 daily rainfall in mm on a 0.25-degree grid.
- [x] Inspected CWC river discharge CSV: 217,538 rows, 40 Kerala stations, 2001–2025.
- [x] Found repeated CWC station/timestamp groups and conflicting discharge values; retained as an explicit quality issue, with no silent deduplication.
- [x] Inspected Kerala 2018 landslide inventory.
- [x] Reviewed landslide metadata and provenance files.
- [x] Verified the DANS metadata for the landslide inventory: dataset-level June–26 August 2018 coverage and CC BY 4.0 license.
- [x] Verified the landslide layer has 4,728 PointZ records (2,223 in Idukki) and no per-point date field.
- [x] Inspected the PLOS supplementary rainfall CSV: 3,286 daily rows at six named locations, 2010-01-01 to 2018-12-30.
- [x] Compared the paper, raster metadata, and QGIS identify results for all 11 flood rasters: valid value 1 is the mapped-water mask interpretation; 0 is NoData/unknown.
- [x] Confirmed the flood TIFFs have byte-identical duplicate copies in two extracted folders; the source packages remain preserved.
- [x] Compared ten dated GSI report locations with nearby landslide records. No per-point dates were assigned because spatial proximity and attributes do not yet establish exact identity; the GSI report itself has conflicting date statements for some locations.
- [x] Refreshed the local ingestion manifest against five registered sources and 15 source files: zero inspection errors; 21 warnings for recorded limitations or remaining license review.
- [x] Built the first source-linked landslide evidence ledger: 4,728 records, unique feature references, source-bundle hashes, original attributes and coordinates, and explicit `NOT_RECORDED` event-time status. No event dates were added.
- [x] Added the CHIRPS CSV to the evidence ledger as 19,716 date-location records; source strings are preserved, with missing location coordinates and CSV units flagged.
- [x] Added the CWC file to the evidence ledger as 217,538 source-row records; all rows are preserved, with repeated and conflicting station/time groups flagged.
- [x] Added all 11 flood GeoTIFFs as scene-level evidence records with filename-derived dates, CRS, bounds, block-counted valid pixel classes, and NoData status.
- [x] Added IMD rainfall as 4,380 date-grid-cell records across 12 cells within the Idukki landslide-point bounding box; dates, coordinates, values, and mm units are preserved, and the approximate boundary is flagged.
- [x] Built a daily evidence index spanning 9,131 calendar dates and 241,645 dated records from all four timed sources; all 4,728 undated landslide features are counted separately in the summary.
- [x] Added a station-centered evidence-link builder that preserves individual CWC rows and links same-day nearest-grid IMD values with distance plus same-day flood-raster pixel samples when available; it makes no causal claim.
- [x] Assessed the Vandiperiyar August 2018 timeline: 41 CWC rows across all 31 days link to same-day IMD rainfall; the highest IMD value (241.34 mm) and highest raw CWC value (1023 m3/sec) both occur on 16 August. The nearest IMD cell is 12.85 km away, and the station pixel is NoData on both available matching flood-map dates (9 and 21 August). Findings are saved in `artifacts/evidence/vandiperiyar_august_2018_timeline_findings.json`.
- [x] Checked the 1023 m3/sec reading against the bundled source CSV: Vandiperiyar, 16-08-2018 08:30, value `1023` appears unchanged at source data row 213057; this rules out a ledger conversion error, but does not independently validate the measurement.
- [x] Expanded the IMD extraction to a transparent 1° by 1° context window around Vandiperiyar: 16 grid cells at 0.25° spacing across 365 days (5,840 records). On 16 August, cells range from 5.42 to 294.69 mm; the nearest cell is 241.34 mm. This large spatial variation means one cell should not stand in for the whole area. Ledger: `artifacts/evidence/imd_vandiperiyar_context_2018.jsonl`.
- [x] Added IMD's 24-hour accumulation window (ending 08:30 IST on the date label) to each station link: 31 CWC observations align at 08:30; 10 were taken at 08:00, 30 minutes before the rainfall window ends.
- [x] Ran a spatial sensitivity check using only the 31 exact 08:30 daily pairs. Spearman correlation ranges from 0.18 to 0.77 across the 16 cells; at the nearest cell it is 0.73, or 0.70 after excluding the unvalidated 1023 reading. This is exploratory for one station and one month, not causal or inferential evidence. Output: `artifacts/evidence/vandiperiyar_august_2018_spatial_sensitivity.json`.
- [x] Checked independent flood-report context: the CWC Kerala flood report identifies Vandiperiyar as a Periyar gauge but its published 8,800 m3/sec peak is for the separate Neeleswaram station. A CWC-sourced Vandiperiyar water-level hydrograph is described as above HFL during 15–20 August, but neither source independently confirms the 16 August 1023 m3/sec discharge entry.
- [x] Found an official CWC annual-report entry listing Periyar at Vandiperiyar in an extreme-flood situation from 14–18 August 2018. This independently supports the event timing, but gives no discharge number for 1023 m3/sec. The CWC flood report also warns that some gauge records were unavailable and estimated discharge could differ, without naming the affected stations.
- [x] Compared the reading with all 14,837 Vandiperiyar rows in the local CWC CSV: 1,023 m3/sec is about 4.96 times the highest pre-2018 row (206.08 m3/sec), but it sits in a multi-day 2018 high-flow sequence (223.7, 1,023, 653.1, 202.6, 375.6, then 74.4). This supports consistency with the reported flood timing, not measurement validation. Summary: `artifacts/evidence/vandiperiyar_cwc_magnitude_context.json`.

## Phase 2 Exit Decision

Proceed to Phase 3 now. Source structure and basic file semantics are sufficiently understood to build a **local, provenance-preserving ingestion prototype**. These open issues do not block ingestion, but they do block stronger event reconstruction or quantitative claims:

- CWC has 3,314 repeated station/timestamp groups; 3,242 contain different discharge values. Preserve each source row and investigate the cause before deriving discharge timelines.
- Landslide points lack event dates. The dated GSI report is a candidate source for selected events, not a validated join; its date conflicts must be resolved before using those dates.
- Flood rasters contain only valid value 1 and NoData 0. Use 1 as a provisional mapped-water mask, and never treat 0 as dry land. The paper does not explicitly document the TIFF integer code.
- The CHIRPS point CSV has no coordinates or units in the file; keep those variables unlinked until verified.
- Licensing/reuse terms remain to be checked for the IMD, CWC, PLOS flood, and CHIRPS inputs before redistribution; the DANS landslide dataset metadata identifies CC BY 4.0. This does not block local analysis or code development.
- Current data include environmental observations and reported landslide impacts, but no independently validated infrastructure network or comprehensive dated road-damage/repair record.

**Next Phase 3 deliverable:** obtain or digitize the Vandiperiyar station's original discharge hydrograph/table to verify the 1023 m3/sec entry, and find dated local infrastructure-impact evidence. CWC independently confirms an extreme-flood period at Vandiperiyar, but the exact discharge remains unverified. The two matching raster pixels remain NoData, and CHIRPS location names lack sample coordinates. The correlation check is a one-event exploratory sensitivity result, not evidence of causation.

**Local setup note:** the repository `.venv` currently lacks `pip`, `xarray`, and `rasterio`, so the standard CLI fails in that environment. The audit manifest was generated with the system Python, which has the optional libraries. Set up the project environment with the documented NetCDF and geospatial extras before relying on the CLI from `.venv`.

## Still Under Investigation

- [ ] Validate Kerala road damage and repair records.
- [ ] Retrieve and inspect KSDMA flood-inundation point data.
- [ ] Investigate satellite-derived flood extent data and acquisition dates.
- [ ] Seek the original flood-map export code or author clarification for the numeric class encoding if a definitive code-level claim is required.
- [ ] Resolve duplicate/conflicting CWC station-time readings and quantify the impact of alternative handling.
- [ ] Verify the six CHIRPS location coordinates and explicit units.
- [ ] Seek independent matching evidence for GSI landslide report sites, including the conflicting date statements.
- [ ] Confirm data licensing and redistribution conditions for every source.
- [ ] Investigate additional infrastructure evidence, including electricity, transport, and public services.
- [ ] Validate spatial and temporal alignment across datasets.
- [ ] Identify evidence gaps and conflicting records.
- [ ] Assess whether the available data supports meaningful disruption reconstruction.
- [ ] Extend and formalise the preliminary related-work review in [Related Work and Research Positioning](related-work-and-differentiation.md); do not make novelty claims before evaluation.

## Architecture Decision

The system architecture is intentionally not finalised.

Technology choices will follow the research findings, data characteristics, and demonstrated requirements.
