# Marketing-terminal professional drafting benchmark

Version: 0.1.2 reference-context update. These requirements are derived from visual review of owner-supplied Panchgram and SMT drawing PDFs, not from a controlled standard or a verified geometric reconstruction. Reference drawing features are examples, not universal mandatory facilities, minimum dimensions, or approved design criteria.

## Source register

| Reference | Observations | Use |
|---|---|---|
| `Plot Plan SMT Rev2-#BW.pdf`, page 1 | Overall Plot Plan, Siliguri Marketing Terminal; title block drawing no. 0101, revision field 5, A0, 1:1500, issued for factory approval; PDF metadata identifies AutoCAD 2015. The filename says Rev2 while the visible title block says Rev 5. | Survey and boundary geometry, plant coordinate grid, railway corridors, tank groups, schedules, title block. Confirm authoritative revision with document control. |
| `Panchgram_Overall Plot Plan.pdf`, page 1 | Overall plot plan with irregular site, railway corridor, roads, facility blocks, future development areas, inter-distance matrix, tabular registers, key plan, notes, legend and formal title block. | Sheet composition, clearance reporting, detailed engineering representation. |

The source PDFs are intentionally not redistributed in this package. Use only authorized local copies. Do not copy owner logos, approval signatures, revision identifiers, or project-specific measurements into a new project. Neither PDF yielded extractable text in the inspection; detailed values must be verified against controlled original drawings and survey data. Vector PDF paths alone are not an authoritative CAD model.

## Observed SMT drafting patterns

- Survey geometry: nonrectangular boundary, labelled boundary nodes, land-limit table (segment lengths and interior angles), northing/easting grid, true north and plant north, external interfaces.
- Railway: long parallel loading/checking/shunting tracks, curved approaches and connections, interfaces with the existing railway, adjacent circulation routes. Track gauge, radii, loading clearances and turnout geometry must be supplied or approved independently.
- Tank farms: MS and HSD groups arranged in regular rows; shell outlines, centerlines, tank tags, dykes and internal circulation; existing and future status conveyed in the drawing/legend. Product tank schedule includes tank service, capacity, dimensions, roof type, tank counts and remarks.
- Circulation: road edges, junctions and curves, site access, truck entry and parking, external road interfaces. Distinguish roads from rail and pipe racks. Emergency access and swept paths require dedicated checks.
- Other blocks: ETP, buildings/sheds, utilities and service areas, green belt and reserved land. Only include facilities required by the project design basis.
- Sheet: landscape A0 drawing, engineering grid and border zones, notes, area chart, legend, key plan, revision and drawing identity, building/shed list, land-limit and product tank schedules.

## Panchgram drafting patterns

- Integrate site geometry, roads, rail, storage and utilities in one coherent model; distinguish current and future facilities.
- Generate the inter-distance matrix from model geometry and a verified, applicable rule library, not by copying reference values.
- Allocate separate sheet regions for plan, clearance matrix, schedules and drawing identity. Increase the single-sheet format rather than shrinking text below project drafting limits.

## Target professional input contract (future engine, not v1 JSON schema)

| Data group | Required information |
|---|---|
| Survey | Units, origin, coordinate reference system, plant north, true north, boundary nodes in order, verified external interfaces, levels where applicable |
| Facility register | Stable ID, service, status/phase, footprint or approved parametric dimensions, orientation, reference point, source and revision |
| Tank groups | Tank shell centres/diameters, roof/service, capacity basis, containment boundary geometry, access features, design source |
| Road/rail/rack networks | Approved centreline geometry, width/gauge as applicable, curves/radii, junctions, access nodes, interfaces, clearance envelopes |
| Rules | Rule ID, controlled edition, clause/table/cell/note, applicability, measurement reference features, limit/units, exception, approval status |
| Drawing sheet | Paper size, scale, view rotation, title block template, notes, legend, schedule requirements, revision/status, plot style |
| Holds | Missing input, accountable discipline, consequence, disposition and approval status |

Unknown design values stay null/HOLD. Existing reference drawings do not authorize assuming another project's equipment, land limits, statutory criteria, railway dimensions, green belt percentage or clearances.

## Target output and review

Generate editable CAD model space at real-world units, paper-space viewport at verified scale, layers and line types for boundaries, road/rail/rack, buildings, tanks, dykes, future work, grid, text, dimensions and hatches. Render PDF/SVG/PNG from the same geometry where supported. Produce facility and tank schedules, land-limit schedule, area chart and traceable clearance register. Include a clearance matrix only when applicable measurement bases and requirements are known; unresolved cells must remain HOLD. Maintain distinction between expected containment overlaps (e.g. tanks inside dykes) and prohibited collisions.

Use project CAD standards for line weights, text sizes and plotting conventions. Check readability at actual print size, no clipped labels, no unintended text/geometry overlaps, line-type differentiation in monochrome, north/scale correctness, table cross-references, and drawing/model/report consistency. Review professional visual quality against both references independently from engineering verification.

## Current implementation boundary

The included v0.1 Python engine remains a rectangular-site, circle/axis-aligned rectangle SVG generator with entered nearest-edge clearance checks. It has no CAD export, irregular geometry, A0 sheet, railway/road assemblies, drawing schedule generation or embedded OISD rule library. Do not claim those target capabilities have been implemented. A professional output request is a development task until a capable engine exists. If only a schematic is possible, label it as such and report unmet acceptance criteria.

## Jogighopa multi-area extension

Read `jogighopa-multi-area-benchmark.md` for the third benchmark, covering separate land parcels, rail spur interface, connected overview/detail sheets, wind rose, licensing zones, underground vessels and focused clearance schedules. Apply all three benchmarks as appropriate to the project, not as universal mandatory facility lists.
