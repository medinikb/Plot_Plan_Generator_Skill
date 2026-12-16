# V3.8.0 road annotation correction

- 88 unittest discovery tests passed (86 inherited and 2 new). New tests check selective road-radius suppression while preserving unrelated radial, diameter and linear dimensions, and preservation of width in the road note.
- Executed `scripts/correct_road_annotations.py` against all three V3.7.0 DXFs. Removed 30 road radius dimensions per drawing; 115/116/116 retained native dimensions and 80 road arcs per option, all model-space entities remaining unchanged on reopening. Zero DXF audit errors and zero remaining matched road radius dimensions. PDF grid vector audit passes all three.
- The revised overall plan excludes repeated kerb and bend radius notes. Radius geometry and removed callout data retained in validation JSON. Current engineering HOLDs remain; no new engineering optimization, AutoCAD application or physical print verification performed.
- Prior releases' test counts are historical; this revision reports the discovery suite actually executed, not the full previous expanded suite.
