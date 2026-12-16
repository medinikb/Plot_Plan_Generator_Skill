# V3.9.0 actual validation, 2026-12-07
- 93 unittest discovery tests passed, including 5 new title-block tests (cell clearance/native geometry, contiguous bands, rollback on overflow, unknown approvals and note overflow).
- A/B/C V3.8 DXFs reopened, right-hand paper-space column replaced, DXFs saved and reopened. All model-space entities and dimension measurements preserved; viewport attributes unchanged. 115 + 116 + 116 = 347 native dimensions retained. No radius annotations reintroduced.
- Each new information column has 81 populated text cells. 0 detected text-to-line conflicts, 0 standalone text overlaps and 0 DXF database errors per sheet.
- Each exported A0 PDF passed actual dotted-grid vector validation (16,999 marks total, median mark 0.25 mm, gap 2.0 mm).
- Fresh Option A generated from the included study-specific script/parameters with the new column integrated. This is not a new engineering optimization.
- Visual inspection of exported A0 Option A and enlarged title block performed; AutoCAD display/physical printing and independent engineering approval remain outstanding. Existing engineering HOLDs persist. Arial font substitution in the PDF renderer may differ from AutoCAD.
