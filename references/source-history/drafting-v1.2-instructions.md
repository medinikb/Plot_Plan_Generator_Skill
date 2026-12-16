---
name: plot-plan-drafting
description: Produce and review professional, editable industrial plot plans and site general arrangements for refineries, petroleum marketing terminals, tank farms and utilities. Use when drafting or revising DXF/DWG-compatible drawings, plotting A0 sheets, dimensioning equipment and roads, applying CAD layers and performing drawing quality checks. Not an engineering safety-code compliance engine.
---

# Industrial plot plan drafting skill v1.2

## 1. Objective and authority
Create a clean, technically traceable engineering drawing, not an illustration. Use exact vector geometry, editable CAD entities and a controlled drawing standard. Apply to new and revised drawings. Drawing quality does not prove engineering compliance.

Precedence: applicable law and approved project engineering requirements; approved owner CAD/drawing standard and project templates; user-approved design basis; this skill's proposed defaults. Resolve conflicts explicitly. Never silently change approved layout geometry for appearance. The default project context is an Indian refinery or marketing terminal; use the separately supplied applicable OISD rules for engineering clearances. No numeric safety clearances are supplied by this drafting skill.

Read `references/SMT_REFERENCE_PROFILE.md` and `references/DRAFTING_STANDARD.md` and `references/CAD_STANDARD.json` before creating or revising a drawing. Read `references/ROAD_JUNCTION_STANDARD.md` whenever roads are created or revised. Read `references/QA_CHECKLIST.md` before release. Use `references/SOURCES.md` for provenance. The optional script `scripts/audit_dxf.py` provides only structural checks; visual and engineering review are separate gates.

## 2. Inputs and engineering holds
Collect plot boundary and units, survey datum/grid, north orientation, equipment tags and footprints, confirmed geometry and dimensions, road geometry, gate arrangement, facility status, project title/drawing number/revision, intended issue and owner templates. Capture the applicable engineering design basis and standards as references. Track inputs as confirmed, assumed, missing or not applicable. Do not fabricate capacities, dimensions, setbacks, survey coordinates or compliance status. If essential geometry is unavailable, generate a clearly marked conceptual illustration or partial engineering draft only; mark missing items in the hold register. Never use assumed geometry for construction or compliance certification.

Default to A0 landscape, model space 1:1 in mm, paper space in mm, project-approved gate arrangement (separate normal entry and exit preferred where appropriate; preserve truck, main and emergency gates), and a light grey dotted coordinate grid unless the approved drawing profile requires another pattern. The gate locations and widths must be based on the project geometry and access study; do not invent or arbitrarily reposition them. Emergency access requirements are independently governed by the project design basis. Maintain existing facility locations and interfaces unless explicitly authorized to change them.

## 3. Execution sequence
1. Inspect approved input drawings and design basis. Record revision, units, coordinate reference and uncertainty. Use an approved reference template where available; distinguish actual approved geometry from graphical examples.
2. Build a canonical geometry register: stable object IDs, tags, shape, model coordinates, dimensions, status, source and hold flags. For safety clearances identify both objects and the prescribed physical measurement surfaces. Do not use labels, strokes or centre distances as substitutes for edge distances.
3. Create model geometry at full scale using native CAD circles, arcs, lines, polylines, blocks and appropriate hatches. Define all referenced layers, text styles, line types and dimension styles before drawing. Set entity properties BYLAYER except approved documented exceptions. Use blocks with attributes for repeatable symbols; prefer closed polylines for areas and boundaries with openings represented explicitly.
4. Compose the A0 paper layout: border, viewport(s), title block, legend, equipment schedule, notes and revision table. Choose the largest approved scale that fits with dimension bands and margins; use multiple sheets/details rather than overcrowding. Lock the final viewport; verify scale in exported PDF. Use a real scale bar and north arrow aligned to the coordinate system. Do not label a drawing NTS if a verified scale is used.
5. Add tags, coordinates, dimensions and leaders from the model. Place labels and dimension lines using collision detection or systematic candidate placement; use an enlarged detail or schedule when space is insufficient. Use native DIMENSION entities, not manually drawn arrows and numeric text. Prefer associative dimensions when the CAD backend supports them; otherwise regenerate dimensions whenever geometry changes and disclose non-associativity.
6. Generate editable DXF (default R2013 or newer compatible format), A0 PDF and preview when tools support them. Generate geometry register, assumptions/holds, drafting QA and engineering review status. If no CAD engine or plotter is available, disclose this and do not claim a drawing has been generated or tested. Never substitute an AI-rendered picture for editable CAD.
7. Run structural audit, independent geometric checks, plot-scale visual inspection and engineering review. Repair issues and re-run checks. Report PASS/FAIL/NOT CHECKED/NOT APPLICABLE with evidence. A draft may be delivered with holds; never label it approved or IFC without authorized approval.

## 3A. Road connectivity (mandatory when applicable)
Apply CAD-ROAD-001 through CAD-ROAD-012 in `references/ROAD_JUNCTION_STANDARD.md`. Generate tangent circular kerb returns at perpendicular T and X connections, smooth concentric edges for constant-width bends, and tangent returns for supported Y-junctions. Use `scripts/road_junction.py` for supported local geometry with explicit input widths, radii and approaches. Connect road centreline graph nodes, trim redundant road edges and match approach interfaces to the surrounding network. Missing design radius or infeasible geometry is a hold; do not assume or silently reduce a radius. Add native width/radius dimensions in the full drawing and separately verify design vehicle swept paths and network connectivity. Report local machine checks separately from unchecked network, visual and engineering checks.

## 3B. Reference-based drafting and data consistency (mandatory)
- Use the SMT reference profile for A0 sheet composition, alphanumeric border zones, plant/true north and optional wind direction, location key plan, land-limit table, area chart, product tank schedule and building register. Do not copy site geometry, capacities, approvals or road widths into new projects.
- Use `scripts/reference_checks.py` with the canonical model register to compute polygon lengths, reflex interior angles, area, tank counts and road interface connectivity. Resolve FAIL and list HOLD/NOT CHECKED. It is not a CAD-network stitching engine.
- Use `scripts/sheet_template.py` for an editable A0 paper-space scaffold, controlled layers and metre dimension style. Replace all placeholders, fit the viewport to actual extents and check print scale. The scaffold is not a completed drawing.
- Show land nodes on the legal polygon; keep boundary wall, fence, green belt, licensing limits and roads independent. Reconcile schedules with unique physical object IDs and geometry; use approved data for stored capacity and flash point. Provide existing/new/future subtotals. Never infer capacity from shell volume.
- Distinguish rail loading/checking/shunting lines, rail and truck gantries, pipe rack and pipe track by native geometry and legend. Explicitly record model units vs displayed dimensions, level datum and coordinate datum.

## 4. Mandatory output conventions
- Clear visual hierarchy: boundaries and major facilities dominate, then secondary detail, then annotations and reference grid. Grid stays subordinate in plotted output; default grey dotted or approved reference pattern.
- Clearly label north references, datum, approved gate functions, facility tags, status, scale, dimensions and units. Separate existing, proposed, future and demolition geometry using project-approved line/status conventions, not colour alone.
- Dimensions are geometric facts, not decorative values. Distinguish actual provided distance from required minimum. Dimension all design-basis critical clearances and key construction references; do not duplicate identical information unnecessarily.
- Preserve engineering layout and line connections. Revision marks must identify changed areas only; retain a change log.
- Use white paper, consistent fonts, controlled lineweights, adequate white space and no unnecessary decoration. No unapproved logos or fictitious drawing numbers/signatures.
- Status note: ENGINEERING DRAFT - FOR REVIEW - NOT FOR CONSTRUCTION, unless another authorized issue status is supplied.

## 5. Completion report
State file formats actually produced; drawing units, scale and issue status; approved inputs and assumptions; unresolved holds; audit results; whether dimensions are associative; whether A0 plotting and AutoCAD opening were verified; and whether engineering clearance verification was performed. Do not imply that a structural audit establishes safety compliance.
