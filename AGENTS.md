# Mandatory execution contract for Plot Plan Generator 4.9.0

Read SKILL.md and references/RELEASE_GATE_STANDARD.md before work. A GitHub URL, README or PDF preview alone is not execution. Use a Python environment with the actual extracted repository and installed requirements. Do not claim a run if no runtime exists.

For a new project, freeze the user-supplied scope and land/exclusion geometry in a basis JSON; build three genuinely different current-project engineering models (A/B/C), validate engineering, and export using the supplied native DXF geometry, typography, sheet and table components. All options must be one physical sheet. Never substitute the legacy SVG renderer, an image, a PDF-only illustration, or historic model geometry. Current layout placement and the native exporter still need an agent-built project adapter. The private benchmark is only a drafting regression; it is not a project solver.

Run `python scripts/study.py audit --basis path/to/frozen_basis.json --out path/to/study` against the actual exported A/B/C folders. Deliver study_gate.json, comparison.csv, fresh reviews, three native DXFs and their one-sheet PDFs. A failed CAD gate is an incomplete deliverable, not a professional release. Engineering FAIL/HOLD blocks a feasible recommendation even when CAD checks pass. Inspect rendered PDFs visually; never state that the automated audit establishes statutory compliance. Explicitly identify any missing inputs, unimplemented functionality or unsuccessful commands.

Keep restricted drawings, surveys, facility registers and private benchmark inputs outside a public repository unless authorized. Read actual controlled project sources at execution time.
