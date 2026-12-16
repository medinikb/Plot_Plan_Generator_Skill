# Controlled drawing-information column and title block (V3.9.0)

## Scope and precedence
This is a paper-space-only owner drafting requirement. Preserve the established plot geometry, viewport, north arrow, coordinate grid, bottom engineering schedules, scale, lineweights, facility colours and all engineering rules. Do not reproduce the P&ID process geometry. Do not replace the overall sheet with an AI image or a different template. Use the existing A0 landscape plan and a prominent bottom-right title block.

## Reference basis
- Owner's attached `Crude_Unloading_PID.pdf`, page 1: right-hand information column, general notes, reference drawings, revision rows with header at bottom, owner/status/project/unit, drawing title and final drawing number/revision/sheet/scale fields. Only composition is referenced. The source file is not redistributed.
- https://github.com/alirezabanisharif/claude-pid-generator/blob/main/skills/pid-generator/scripts/pid_sheet.py (reviewed blob 5afa78e510a0632ddfba920f47c65e286e4586e4): bottom-up title/revisions/references and top-down notes arrangement. Independently implemented using native DXF text and lines; SVG dimensions are not copied. The reference P&ID is not a design input to the marketing terminal.

## A0 default geometry (paper mm)
The existing study plan has right-column bounds X=940 to 1170, Y=20 to 813. The main viewport and schedules remain untouched. Use the following contiguous bands, from bottom to top:

| Band | Y min / max | Height |
|---|---|---:|
| Title | 20 / 145 | 125 |
| Revisions | 145 / 200 | 55 |
| Reference drawings | 200 / 248 | 48 |
| Legend | 248 / 404 | 156 |
| General notes / holds | 404 / 565 | 161 |
| Land and roads | 565 / 651 | 86 |
| Engineering screening | 651 / 813 | 162 |

The bottom-right title block is 230 x 125 mm, with a separate 55 mm revision block and 48 mm reference block immediately above it. Keep related notes, legend and reference information in the same column. Use shared borders without duplicate lines. Adapt only for explicitly different paper sizes or more data; increase the single-sheet paper size rather than overflow or reduce readable text. For other layouts reserve a clear panel first, then adapt the paper-space coordinates and revalidate. Do not claim a generic arbitrary-sheet placement solver.

## Text, metadata and CAD requirements
- Drawing title 7 mm paper height, bold style; section headings and status/owner 5 mm; project/unit and notes 3 mm; drawing identifiers 3.5 mm; reference and revision labels at least 2.5 mm. Existing font styles and lineweights retained. Keep 3 mm horizontal and 1 mm vertical cell clearance. No truncation or shrinking to fit. Use editable native TEXT and LINE entities, not raster images.
- Populate actual drawing title, number, project, unit, revision, sheet, scale, date and revision description from project records. Unknown owner, document IDs or engineering references are HOLD. Never invent signatures or approvals. The supplied demo retains its existing drawing numbers, sets revision 01 for the title-sheet change, and leaves BY/CHK/APP blank. The demo is engineering draft, not for construction.
- Notes and legend must reflect actual geometry and status. OISD engineering checks remain separate; no drawing format implies compliance.

## Execution and acceptance
Use `scripts/controlled_title_block.py::draw` for new native A0 column with supplied metadata and notes. `replace_demo_column` is a study-specific adapter, not a generic classifier. `scripts/demo_v36.py` now invokes it during fresh generation. For the existing A/B/C V3.8 demonstration, run `python scripts/revise_title_block.py SOURCE_DIR OUTPUT_DIR`. It preserves model entities, dimension measurements, viewport and bottom schedules. Do not apply the demo adapter to an unrecognized sheet. Older historical generators are diagnostic only; apply the new column with appropriate metadata and verify available paper-space area before any release.

Reopen DXF; run `drafting_profile.audit`, cell-bound checks, DXF database audit, road annotation policy and grid audit. Verify viewport scale, no model change for title-only revision, actual exported PDF dots, and visually inspect the full sheet and detail crop. AutoCAD display, physical print and independent engineering verification remain HOLD.
