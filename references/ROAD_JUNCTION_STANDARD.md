# Road connectivity and junction drafting standard v1.1

## Authority and scope
This is a proposed industrial drafting convention based on the user's reference screenshot of a perpendicular T-junction and the approved request to incorporate the proposed connectivity rules. It is not a road-design or OISD standard. Project-approved road alignments, widths, kerb radii, traffic and design vehicle requirements govern. No numeric road design defaults are authorized. Do not change an approved alignment to improve presentation without authorization.

## Geometry and CAD rules
| ID | Requirement |
|---|---|
| CAD-ROAD-001 | Perpendicular vehicular T and four-way junctions use tangent circular kerb returns at each connecting corner. No sharp corner unless explicitly approved as a special design exception. |
| CAD-ROAD-002 | Use actual edge offsets from centreline by half the approved road width. Support differing branch widths; changes in through-road width require approved transition geometry. |
| CAD-ROAD-003 | Trim road edges at tangent points; no redundant road edges across open junction mouths, duplicate geometry or interior crossing lines. |
| CAD-ROAD-004 | Use exact native CAD LINE, ARC or bulged LWPOLYLINE geometry. Circular returns meet adjoining straight edges tangentially, not merely with coincident endpoints. |
| CAD-ROAD-005 | ROAD_EDGE uses continuous 0.35 mm lines; ROAD_CENTER uses thin chain lines, 0.18 mm printed lineweight, per baseline CAD_STANDARD.json. Keep BYLAYER. Verify actual dash scale on final sheet. |
| CAD-ROAD-006 | Connect centreline graph at a common junction node (T/X/Y); use a continuous curved centreline at a bend. A crossing without a physical connection must not become a graph node. |
| CAD-ROAD-007 | Match each junction approach interface to the adjacent road's edge points, centreline, heading and width. Trim or replace original approach entities; never add a second set over existing roads. No internal caps or seams; caps used in isolated computational footprint checks are not emitted to DXF. |
| CAD-ROAD-008 | Use concentric inner/outer circular curves for constant-width 90-degree bends: R_inner = R_center - W/2, R_outer = R_center + W/2. Reject R_center <= W/2. |
| CAD-ROAD-009 | Dimension actual road widths with native editable CAD dimensions between physical edges. Omit kerb and bend radius callouts on the overall plot plan; retain actual radii in geometry and engineering records. Radius dimensions may appear on a separate road detail only when requested. Distinguish kerb radius, road centreline radius and design vehicle turning/swept-path requirements. |
| CAD-ROAD-010 | Missing radii, widths, alignments, insufficient approach lengths, incompatible transitions and unresolved junction collisions are engineering holds; no invented value or silent radius reduction. |
| CAD-ROAD-011 | Verify road footprint against surrounding facilities, dykes, plot boundary, other junctions, gates and emergency access constraints. Verify global network connectivity and route availability. |
| CAD-ROAD-012 | Independently verify design vehicle swept paths, clearances, grade, drainage and applicable project requirements. Geometric continuity alone is not evidence of vehicular or statutory compliance. |

## Local generation method
1. Obtain a common node, outward approach headings, widths and available lengths, and individually approved return radii. For a constant-width bend, obtain the centreline radius instead.
2. Sort outgoing rays counterclockwise. For adjacent rays bounding an angle below 180 degrees, offset each ray toward its sector by its half-width plus return radius. The intersection of those two offset lines is the circular return centre. Project perpendicularly to the original road edge lines for tangent points. Trim straight lines and connect with the shorter circular arc. Opposite equal-width approaches form a continuous straight road edge.
3. Confirm tangent points fit inside available approaches; validate continuity, tangency, and the complete local footprint before emitting geometry. Reject invalid inputs instead of clipping or resizing returns.
4. Insert geometry into the approved drawing, not over original untrimmed road entities. Match interface endpoints and remove duplicate lines. Run network-wide connectivity, clearance and collision checks independently.
5. Generate native width dimensions (road radii recorded separately) using the approved dimension style, add junction IDs and record source/approval status for radii and widths. Inspect plotted road edges, centreline pattern, and annotations.

## Implementation scope
`scripts/road_junction.py` implements isolated local junctions: perpendicular T (equal through-road widths, branch can differ), perpendicular X (independent widths, local geometry must fit), Y (three sectors each strictly below 180 degrees), and constant-width 90-degree bend. All support arbitrary global rotation. The script consumes explicit mm geometry, returns exact LINE/ARC primitives, approach interface points and a local validation record. Polygon validity and centreline containment are checked using arcs sampled at <=1-degree intervals; line/arc tangent and endpoint checks are analytic within implementation tolerances. Native DXF ARC entities remain editable. The script does not auto-discover junctions from existing DXF, stitch a complete road network, check surrounding facilities, produce native dimensions or compose a full drawing sheet. These remain mandatory downstream integration steps as applicable. Do not claim CAD-ROAD-007, 009, 011 or 012 passed on local generation alone.

### Input contract
See `examples/t_junction_input.json`. `kind`: T, X, Y or BEND. `units`: mm. `node_mm`: explicit local origin in project coordinates (default [0,0] only for standalone local geometry). Each leg has a unique ID, outward angle in degrees CCW from +X, width and length from node to approach interface in mm. For each sector <180 degrees specify return radius keyed `firstLeg->nextLeg` in counterclockwise order, including wraparound when applicable. For BEND specify `centerline_radius_mm`; returns are derived from width. The CLI output is a DXF plus a same-stem JSON geometry/check record. Illustrative example values are not approved design parameters. Use `emit(model, doc)` with a configured target DXF document to integrate; the caller must define required layers and trim adjacent roads, dimensions and line scaling. Never overwrite approved drawings without authorization.

Run from the skill root:
```sh
python -m pip install -r scripts/requirements.txt
python scripts/road_junction.py examples/t_junction_input.json examples/t_junction_demo.dxf
python scripts/test_road_junction.py
```

### Full-network width annotation
Every straight road link must have a native transverse edge-to-edge width dimension in the plot plan or referenced detail. Gate approach dimensions may share the gate clear-width dimension only where the two coincide. Omit road radius callouts from overall plans; verify every link and its actual dimension definition points in the exported DXF.
