# Structural audit smoke test

Tested with ezdxf 1.4.4. Two synthetic DXF checks executed successfully:

- Positive fixture: compliant used layers, grid, native linear dimension, mm units: PASS.
- Negative fixture: fixed dimension text override: correctly flagged FAIL.

This fixture is not a plot plan. No AutoCAD opening, A0 PDF rendering, collision checks, full geometry validation or OISD compliance testing was performed.

## v1.1 road junction regression tests
Executed with ezdxf 1.4.4 and Shapely 2.1.2. Eight unittest methods passed, including four positive junction type subcases: unequal branch-width T, rotated X, Y and 90-degree bend. Positive cases saved/reopened native DXF, checked database audit, arc count, radius and endpoints, and BYLAYER colour/linetype. Additional rotated bend across 0 degrees passed. Negative cases correctly rejected missing radius, inadequate approach length, unequal through-road width, too-small bend centreline radius, invalid units and unsupported skew T. The illustrative T-junction DXF and JSON were generated successfully. No AutoCAD plotting, full-network stitching, automatic dimension generation, facility collision review, swept-path or OISD review was executed. The original v1.0 structural smoke test record above is retained; it was not rerun in this update.

## v1.2 reference-based regression (executed)
Python with ezdxf 1.4.4 and Shapely 2.1.2. All 10 new unittest methods and all 8 retained road-junction methods passed (18 total). Tests cover rectangular area/perimeter, reflex angle and winding, invalid polygon, green-belt union and outside boundary, status counts and missing/duplicate tank data, matched/mismatched/disconnected road interfaces, invalid interface width, A0 dimensions/layers/viewport lock and DXF reopening, ten schematic legend blocks, and native 7500 mm dimension rendered as 7.5 m. Initial dimension test identified decimal comma; fixed DIMDSEP to decimal point and retested. Initial scaffold generation identified MSLTSCALE unsupported as DXF header by ezdxf; omitted from header, retain application instruction. Synthetic register returns PASS_SCOPED. A0 editable scaffold generated and re-opened without audit fixes or errors. Old v1.0 structural smoke tests not rerun. No actual AutoCAD print, completed drawing rendering, survey reconciliation, network stitching, vehicle swept-path, CAD collision or OISD check performed. Reference PDF visually reviewed only; no facility geometry was reconstructed.
