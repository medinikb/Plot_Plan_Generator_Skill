# V3 mandatory engineering release gate

Before land/cost ranking run `oisd_review.py` on every canonical model. Confirm all facility-pair rows, source editions, bay centres, dyke containment, tank height and toe, road-bounded dyke cells and incompatible independent blocks. Retain FAIL and HOLD rows. Do not promote MEETS_NUMERIC to PASS. No held/rejected layout is feasible. See OISD_ENGINEERING_STANDARD.md.

# Plot plan release checklist

For each item record PASS / FAIL / NOT CHECKED / NOT APPLICABLE, evidence, responsible reviewer and corrective action. Do not mark PASS solely because an agent generated a drawing. Separate visual, engineering and machine checks.

| ID | Acceptance requirement | Method |
|---|---|---|
| CAD-01 | DXF opens; no unrepaired CAD database errors | DXF audit and independent CAD viewer |
| CAD-02 | Model mm, geometry 1:1, coordinate reference recorded | Header and known-distance geometry check |
| CAD-03 | Production layers approved; patterns defined; properties inherited | Entity/layer inspection |
| CAD-04 | Grid approved pattern, light, labelled and datum-aligned | Layer check and plotted visual review |
| CAD-05 | Line hierarchy and status legend match actual representation | Plot visual review |
| CAD-06 | Native editable geometry, text, and dimensions; no image-only substitute | Entity inspection |
| DIM-01 | All dimensions trace to exact model geometry and appropriate surfaces | Independent geometric calculation |
| DIM-02 | No hardcoded/contradictory controlling dimension values | Entity and dimension register check |
| DIM-03 | Mandatory clearances and locating dimensions present or held | Engineering rulebook review |
| DIM-04 | No avoidable overlaps/crossings, overall dimension outermost | Visual and collision review |
| DIM-05 | Text heights, arrows, offsets appropriate at plot scale | Plot and style inspection |
| GEO-01 | All approved facility footprints, tags and statuses match inputs | Geometry register comparison |
| GEO-02 | Exactly one normal ENTRY and one normal EXIT for new owner layouts; separate openings; emergency access independently verified; widths known or held | Access plan visual review |
| GEO-03 | Road/rail circulation, turning and emergency access feasible | Independent operations/engineering review |
| GEO-04 | Engineering minimum distances checked with correct measurement surfaces | Separate OISD/project rule validation |
| SHEET-01 | Correct A0 landscape layout, viewport scale and graphic scale | PDF page size, known-length measure |
| SHEET-02 | North, datum, legend, equipment list, notes, title block and revision | Visual review |
| SHEET-03 | No clipping, font substitution, illegible detail or grid obscuration | Full sheet and detail render inspection |
| SHEET-04 | Grey grid remains grey in intended print settings | Actual plot output review |
| REV-01 | Revisions limited to authorized scope; change log complete | Geometry delta and revision register |
| REL-01 | Holds and assumptions documented; correct draft/issue status | Human review |
| REL-02 | Competent engineering and owner approval received where required | Documented authorization |

Suggested report fields: rule_id, result, evidence, location_or_object_id, severity, correction, reviewer. No construction issue until required approvals and engineering holds are resolved. The supplied script covers only selected CAD database, unit, layer, grid, and dimension-override checks. All other checks require separate evidence.

## Road junction checks (when applicable)

| ID | Acceptance requirement | Evidence |
|---|---|---|
| ROAD-01 | Approved widths, radii and headings; missing inputs held | Design register |
| ROAD-02 | Correct circular returns and tangent edge connections | Local analytical check and native entity inspection |
| ROAD-03 | No internal redundant edges, intersecting returns or duplicate lines | Local sampled footprint plus full-network CAD review |
| ROAD-04 | All interfaces match neighboring roads and graph connects intended gates/facilities | Network connectivity review |
| ROAD-05 | Native road width dimensions correct; road radii verified in geometry without overall-plan callouts; printed line patterns readable | CAD and plot review |
| ROAD-06 | Governing design vehicle swept paths and external clearances verified | Independent engineering review |

Apply CAD-ROAD-001 through CAD-ROAD-012 in ROAD_JUNCTION_STANDARD.md. The local junction script does not pass ROAD-04, ROAD-05 or ROAD-06 on its own.

## Reference-based release checks (v1.2)
| ID | Acceptance requirement | Evidence |
|---|---|---|
| REF-01 | Land polygon valid, ordered nodes unique, segment lengths/angles and area reconciled | Canonical register calculation; compare survey |
| REF-02 | Legal boundary, physical wall/fence, green belt, licensed limits independent | Geometry and visual review |
| REF-03 | Model/display units and precision explicit; verify known length and scale | DIMSTYLE and measured plot |
| REF-04 | Plant and true north relationship confirmed; wind only when sourced | Survey and design basis |
| REF-05 | Product tank schedule includes service, flash point/class, stored capacity, dimensions, roof/type and status counts | Register and data source reconciliation |
| REF-06 | Tank tags unique; statuses and footprints correspond with drawing | CAD-to-register comparison |
| REF-07 | Building/shed register, land limit table, area chart and key plan present or held | Sheet inspection |
| REF-08 | Alphanumeric border zones, panels clear, viewport scale correct | Paper-space inspection and render |
| REF-09 | Rail, pipe rack/track, dyke, fence and status symbols distinguishable in monochrome | Legend and plot review |
| REF-10 | Road interface edge endpoints, centre and widths match; required graph nodes reachable | Canonical interface checker and CAD inspection |
| REF-11 | No duplicate internal edges at stitched junctions; external clearance and swept path checked | Network geometry and engineering review |
| REF-12 | Revision metadata follows actual transmittal; no inherited approval or redline assumption | Revision control review |

## Multi-option release gate (v2.2.0)
Apply OPT-01 through OPT-11 in LAYOUT_OPTION_STANDARD.md. Check common inventory and capacity; land-area objective, candidate distinctness, hard-gate evidence, Pareto comparability, independently audited DXF/PDF for each option, and cost sensitivity/decision record. Missing drawings or engineering evidence are explicit holds. Do not release a failed candidate or count a synthetic comparison as a completed drawing study.

## Outline-only colour release gate (V2.3.1)
- No area fill, solid hatch, shading or *_FILL layer in the plan model. Preserve coloured boundaries and black annotations; grey dotted grid. Verify each exported sheet visually.

## Frontage siting
Check all three canonical models using `terminal_siting.py` through `oisd_review.py`. At least one must require and pass CONTROL-BEHIND-ADMIN; report all missing water inventory, actual access and other holds.

## V3.3 rear tankage acceptance
For each option check every product dyke using REAR-TANKAGE-* results: full inward-depth ordering, actual frontage, valid inventory, all current non-product facilities ahead. Reject negative ordering margins, HOLD missing geometry and conflicts; retain independent OISD and access gates. Verify all three options, not merely one.

## V3.4 reserve and railway acceptance
- Calculate reserve polygon area as a percentage of actual legal land (no default minimum); entire polygon behind deepest current facility and current road/berm extent; no occupied/road overlap. Show unfilled reserve boundary, dimensions, area and percentage on each DXF. Future developability HOLD.
- Where rail is requested, all options use the user-specified total wagon count; at least one continuous single spur and one two-spur layout. If excluded, no rail infrastructure. Verify geometry, usable interval, pitch, end allowances, assigned capacity and matching CAD schedules; railway operations HOLD until independently approved.
- Run per-layout OISD review and cross-option review_study; do not bypass unresolved checks.

## V3.5.0 final drafting gate
Run drafting_profile.py on reopened CAD after colour treatment. Review all errors and overlap holds, print-scale text, dimension blocks, title and table fit, line/label intersections, fonts and monochrome proof. Drafting approval remains HOLD until independent review.

## Mandatory paper-space schedule and annotation clearance (V3.6.0)
Use `scripts/schedule_layout.py` for new native editable schedules and `drafting_profile.audit()` after reopening every DXF. Keep table extents at least 3 mm inside the inner drawing frame; cell content must have at least 3 mm horizontal and 1 mm vertical padding, with vertical centring and a minimum 2.5 mm printed text height. Reject undersized rows, mismatched column widths and overflowing labels; enlarge cells, rearrange panels or increase the single-sheet size, never shrink text below the standard. Use SCHEDULE layer 0.18 mm lineweight. Audit standalone paper-space text extents against plotted straight LINE and LWPOLYLINE segments, including frame and table lines; require 0.5 mm clearance after half stroke thickness. Any detected violation is a drafting FAIL. Retain independent full-sheet review for model-space text versus geometry, dimension-block internals, curved geometry, blocks and font/plot-driver substitution. `scripts/demo_v36.py` is a reproducible study-specific terminal adapter (use `examples/terminal_v36_parameters.json`); all three concepts retain engineering HOLD. No engineering approval is implied.

## V4.3 emergency access gate
- [ ] Three unique gate roles, boundary openings, internal road connection, outward direction and label on same sheet; no wall across opening.
- [ ] Verify independent external approach, clearance, swept path, unobstructed operation, emergency scenarios and safe destination; no reserve double counting. Missing or invalid gate FAIL; unverified external approach HOLD.
