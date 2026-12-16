# V4.9.0 actual validation (2026-12-16)

- `python -m unittest discover -s tests`: 176 tests passed (172 inherited, 4 new).
- Historical Singimari Rev09 private models: A and B generated through the new benchmark command; the execution window interrupted C. C was restarted using the same native adapter, then `study.py audit` ran successfully against all three actual outputs. No claim of uninterrupted end-to-end completion.
- The relocated private adapter was additionally run from a separate directory via PYTHONPATH for A, with success.
- Three native A0 PDFs and DXFs were reopened and checked. Each: 53 dimensions, 76 native road edge arcs, 7,094 exported grid marks, no detected standalone text overlap or DXF database errors/fixes. Study CAD gate returned AUTOMATED_CAD_SCREEN_PASS.
- Each model retains 677 pair HOLDs, 68 engineering gate HOLDs, one mapped shared-corridor failure. All three are REJECT_OR_REDESIGN engineering concepts. Do not recommend for construction or statutory submission.
- The attached P1 PDF was rendered and inspected; it does not supply a canonical editable engineering model. New ROW/blue-feature restrictions require verified geometry. The historical benchmark is NOT a revision of P1.
- No autonomous arbitrary-inventory placement or fully general CAD export implemented; source and draft audit limitations remain. The project-specific engineering adapter must be supplied for new projects.
