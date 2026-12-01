# RippleTrace

**Evidence-Driven Infrastructure Disruption Intelligence Platform**

RippleTrace is a research-driven platform for reconstructing how disruptions affect interconnected infrastructure systems over time.

It aims to combine temporal and geospatial evidence from multiple sources to investigate infrastructure incidents, identify potential dependencies, and reconstruct disruption timelines.

## Core Principles

- Evidence before assumptions.
- Clear separation of observed, corroborated, inferred, and simulated information.
- Explicit source provenance and data-quality tracking.
- Temporal and geospatial analysis.
- Uncertainty and conflicting evidence must remain visible.
- Correlation must not be presented as proven causation.

## Initial Research Pilot

**Event:** Kerala Floods — August 2018  
**Initial geographic focus:** Idukki district, Kerala, India.

### Data sources under validation

| Source | Data | Status |
|---|---|---|
| IMD | Gridded rainfall, 2018 | Locally inspected |
| CWC / NWDP | River discharge observations | Locally inspected |
| University of Twente / DANS | Kerala 2018 landslide inventory | Locally inspected |
| Kerala LSGD | Road damage and repair records | Research ongoing |
| KSDMA | Crowdsourced flood-inundation points | Raw data validation pending |
| NRSC / ISRO | Satellite-derived flood information | Research ongoing |

## Current Development Status

This repository is an early research and development workspace.

We are validating source coverage, temporal precision, spatial accuracy, licensing, provenance, and limitations before finalising the system architecture.

No causal relationships or infrastructure dependencies are assumed without supporting evidence.

## Repository Structure

- `docs/research/` — Problem definition and research progress.
- `docs/data-sources/` — Dataset documentation and validation.
- `src/rippletrace/` — Initial application code.
- `tests/` — Automated tests.

## Project Status

Research and initial development in progress.
