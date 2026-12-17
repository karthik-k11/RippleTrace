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

## Phase 2 Exit Decision

Proceed to Phase 3 now. Source structure and basic file semantics are sufficiently understood to build a **local, provenance-preserving ingestion prototype**. These open issues do not block ingestion, but they do block stronger event reconstruction or quantitative claims:

- CWC has 3,314 repeated station/timestamp groups; 3,242 contain different discharge values. Preserve each source row and investigate the cause before deriving discharge timelines.
- Landslide points lack event dates. The dated GSI report is a candidate source for selected events, not a validated join; its date conflicts must be resolved before using those dates.
- Flood rasters contain only valid value 1 and NoData 0. Use 1 as a provisional mapped-water mask, and never treat 0 as dry land. The paper does not explicitly document the TIFF integer code.
- The CHIRPS point CSV has no coordinates or units in the file; keep those variables unlinked until verified.
- Licensing/reuse terms remain to be checked for the IMD, CWC, PLOS flood, and CHIRPS inputs before redistribution; the DANS landslide dataset metadata identifies CC BY 4.0. This does not block local analysis or code development.
- Current data include environmental observations and reported landslide impacts, but no independently validated infrastructure network or comprehensive dated road-damage/repair record.

**Next Phase 3 deliverable:** add a focused IMD rainfall adapter, then build a joined query/view over the four source ledgers that keeps the raw evidence separate from any inferred links.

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
