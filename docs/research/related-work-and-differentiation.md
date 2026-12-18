# Related Work and Research Positioning

**Status:** Preliminary landscape review; not a systematic review or a novelty claim.  
**Reviewed:** 12 December 2026.

## Purpose

RippleTrace's working hypothesis is that infrastructure disruption intelligence can be made more defensible by reconciling heterogeneous observations in space and time, keeping each analytical claim connected to its source evidence, and making uncertainty and missing evidence visible during historical reconstruction.

This is a research direction, not an established innovation claim. Flood mapping, exposure analysis, infrastructure dependency modelling, uncertainty analysis, and knowledge graphs all have substantial prior work. The useful research question is whether RippleTrace can make their evidence integration more reproducible and auditable for data-poor historical events.

## Existing work and systems

| Area | Existing capability | Relevance and boundary for RippleTrace |
|---|---|---|
| Kerala flood mapping | Tiwari et al. mapped the 2018 Kerala floods from Sentinel-1 SAR using Otsu thresholding and Google Earth Engine, assessed map accuracy, compared inundated areas, and considered historical rainfall. | This is a direct pilot-event source and demonstrates that event-specific flood classification and rainfall context already exist. RippleTrace should not present flood-map production as its contribution. The released rasters still require careful handling of their class and NoData semantics in this project. [Paper](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0237324). |
| Operational flood forecasting and monitoring | Copernicus GloFAS provides river-flood forecasts and seasonal streamflow outlooks; its Global Flood Monitoring component processes Sentinel-1 observations with multiple detection algorithms. NASA LANCE also provides near-real-time global flood products. | These systems address operational monitoring and forecasting at broad scales. RippleTrace's Kerala pilot is a historical, multi-source reconstruction problem; it should complement rather than claim to replace operational services. [GloFAS](https://global-flood.emergency.copernicus.eu/general-information/about-glofas/), [NASA LANCE flood products](https://lance.modaps.eosdis.nasa.gov/flood/). |
| Emergency mapping | Copernicus EMS creates satellite- and aerial-imagery-derived maps for preparedness, response, and recovery, and documents data quality and imagery-availability limitations. | Strong existing capability for event mapping and impact products. Its documented dependence on image availability and quality reinforces the need to preserve observation footprints, acquisition windows, and coverage gaps in any reconstruction. [CEMS Earth observation data](https://mapping.emergency.copernicus.eu/about/using-of-earth-observation-data/). |
| Infrastructure exposure and cascades | DISruptionMap combines GIS-based direct-impact models with Bayesian-network service-dependency models to assess direct and indirect service disruptions. It notes that severe historical cascade data are scarce and expert knowledge is often needed. | This overlaps directly with any future RippleTrace cascade or infrastructure-risk feature. A generic GIS overlay or dependency graph is not a differentiator. RippleTrace could contribute upstream evidence qualification and historical observation alignment, while clearly distinguishing observed asset impacts from modelled service consequences. [DISruptionMap paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC11833130/). |
| Geospatial knowledge graphs | Hahmann and Kedrowski define an ontology pattern for utility connections and instantiate a geospatial knowledge graph to reason about flood-related cascading failures. | A knowledge graph alone is not novel. RippleTrace would need to show a specific improvement in evidence traceability, source disagreement, temporal/spatial admissibility, or uncertainty communication, and compare against simpler representations such as linked tables. [COSIT 2024 paper](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.COSIT.2024.21). |
| Multi-hazard and cascade concepts | A review of research and Swedish risk practice reports conceptual ambiguity around multiple hazards and cascading effects, inconsistent distinctions between hazards, impacts, and knock-on effects, and practical constraints in local uptake. | RippleTrace should define its event, hazard, impact, asset, service, and cascade terms explicitly. It must not turn temporal or spatial co-occurrence into causal edges. [Barquet et al., *Disasters*](https://onlinelibrary.wiley.com/doi/10.1111/disa.12591). |

## Provisional differentiation hypothesis

The most defensible candidate is **evidence-qualified historical reconstruction**, rather than another flood detector, dashboard, knowledge graph, or risk score. A reconstruction should preserve and expose, for each claim:

- its source records and immutable source-file identity;
- the observation period and spatial support actually represented by each source;
- transformations and matching rules used to associate records;
- whether a relation is directly observed, independently corroborated, inferred, or simulated;
- conflicts, missingness, semantic ambiguity, and uncertainty that affect the claim;
- how the conclusion changes under plausible alternative time windows, spatial matching rules, or source interpretations.

This hypothesis is only valuable if implemented as analytical behaviour and evaluated against baselines. Provenance metadata by itself is not a research contribution, and a new label for familiar pipeline practices would not establish novelty.

## Kerala pilot: what can and cannot be established

The current candidate sources illustrate why evidence qualification may matter:

- IMD daily gridded rainfall date labels refer to the preceding 24 hours ending at 08:30 IST. The station-link output now records this accumulation window and each river-reading offset; see the [IMD gridded rainfall catalog](https://developers.google.com/earth-engine/datasets/catalog/IMD_RAINFALL).
- Vandiperiyar CWC observations are irregularly timed and include duplicate-looking timestamps with different precision; records need retention and explicit reconciliation findings.
- The flood rasters have a documented zero/NoData versus binary-class interpretation conflict; affected area cannot be treated as fully observed without resolving valid-data coverage.
- The landslide inventory lacks individual event timestamps; it supports spatial association but cannot establish event order or rainfall-to-landslide timing on its own.
- Proximity between an observation and an asset is exposure evidence, not proof of damage, service failure, or causation.

As a result, the pilot can test whether a reproducible system surfaces these constraints and how they affect inferred relationships. It cannot currently validate a complete disruption cascade or precise landslide event sequence unless additional timestamped impact evidence is found.

## Research questions to test

1. **Temporal reconciliation:** How much do candidate rainfall–discharge associations change when observation windows, time zones, and sampling irregularity are represented correctly instead of joining on calendar date?
2. **Spatial support and coverage:** How do exposure estimates change when raster valid-data coverage, CRS, resolution, and positional uncertainty are respected rather than treating the raster footprint as uniformly observed?
3. **Evidence traceability:** Can an independent reviewer reproduce a selected incident claim from its source files, hashes, transformations, configuration, and validation findings?
4. **Uncertainty sensitivity:** Which sources or assumptions drive the uncertainty in a reconstruction, and do alternative plausible interpretations materially change the result?

These should be narrowed after the source data and available ground truth are assessed. Do not promise causal identification from this observational pilot.

## Evaluation plan

Use fixed event/source snapshots, versioned configurations, and documented inclusion rules. Evaluate concrete outputs rather than a broad platform claim:

| Property | Candidate measure |
|---|---|
| Temporal alignment | Count and proportion of matched observations under each declared window rule; disagreement between calendar-date and observation-window baselines. |
| Spatial exposure | Recompute overlap under declared CRS, resolution, and valid-data masks; report eligible versus unobserved area separately. Compare with an independently published map or ground-truth subset only where its definitions are compatible. |
| Record preservation | Reconcile source and output counts; report every excluded, invalid, or unresolved record with a reason and source reference. |
| Reproducibility | Re-run from identical source hashes and configuration; compare deterministic outputs and lineage manifests. |
| Claim traceability | Reviewer task: trace a sample of claims to source rows/pixels and reproduce the transformation; report completion rate, time, and errors. |
| Uncertainty sensitivity | Perturb defensible temporal windows, spatial tolerances, and unresolved class interpretations; report changes in claim status and exposure summaries. Do not collapse these dimensions into an unvalidated single confidence score. |

Baselines should include straightforward date-based joins and spatial overlays, clearly marked as naive comparison baselines, plus relevant source-specific published results. Evaluation should report failure cases and missing ground truth, not only successful examples.

## Current position and next evidence needed

At present, RippleTrace's defensible distinction is a **hypothesis about disciplined integration and auditability**, not a demonstrated technical novelty. Before asserting a research contribution, the project needs:

1. a broader, reproducible literature search covering data provenance, spatiotemporal entity resolution, disaster event reconstruction, uncertainty propagation, and infrastructure impact assessment;
2. a map of available timestamped road, bridge, building, or service-impact evidence for Kerala 2018;
3. a working end-to-end reconstruction on a small, explicitly bounded event slice;
4. baselines and an evaluation dataset independent of the implementation;
5. evidence that the proposed workflow improves reproducibility, reviewer traceability, or robustness to uncertain alignment over simpler workflows.

Until those tests exist, describe RippleTrace as investigating these contributions, not as uniquely solving them.

## References

- Barquet, K. et al. (2024). “Conceptualising multiple hazards and cascading effects on critical infrastructures.” *Disasters*. https://doi.org/10.1111/disa.12591
- Hahmann, T. and Kedrowski, D. K. (2024). “An Ontology and Geospatial Knowledge Graph for Reasoning About Cascading Failures.” COSIT 2024. https://doi.org/10.4230/LIPIcs.COSIT.2024.21
- Tiwari, V. et al. (2020). “Flood inundation mapping—Kerala 2018; Harnessing the power of SAR, automatic threshold detection method and Google Earth Engine.” *PLOS ONE*, 15(8), e0237324. https://doi.org/10.1371/journal.pone.0237324
- “Dependent Infrastructure Service Disruption Mapping (DISruptionMap): A method to assess cascading service disruptions in disaster scenarios.” *International Journal of Disaster Risk Reduction*. https://pmc.ncbi.nlm.nih.gov/articles/PMC11833130/
