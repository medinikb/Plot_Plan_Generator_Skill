---
name: plot-plan-generator
description: Generate scaled draft marketing-terminal layouts and traceable clearance registers; use owner drawing benchmarks to guide professional CAD development and distinguish supported features from engineering holds.
---

# Marketing terminal plot plan skill

## Read first

Read `references/terminal-drafting-benchmark.md` and `references/professional-acceptance-checklist.json` relative to this skill. Read the repository README and examples/demo.json for the current executable engine. Read `references/jogighopa-multi-area-benchmark.md` for multi-area and linked sheet requirements. The SMT, Panchgram and Jogighopa drawings are visual benchmarks, not governing rules or reusable project dimensions. Use authorized reference PDFs only.

## Choose the actual task

- For schematic draft generation, use `scripts/generate.py` with the existing v1 JSON schema.
- For professional EPC-style drawings, compare the requested scope with the acceptance checklist before generation. The current engine cannot meet all professional criteria. Extend or use a verified CAD engine if available; otherwise report the specific unmet criteria and label any output as a schematic draft. Do not pretend a stylized SVG is CAD or a fully compliant engineering drawing.
- For code development, preserve the original tests and inputs; implement target features incrementally with regression tests, independent geometry checks, actual CAD import/open verification and print review. Do not mark requirements passed solely because the script ran.

## Workflow

1. Confirm project type, survey/coordinate origin, units, true and plant north, boundary geometry, equipment footprints, design basis, issue status and sheet size/scale. Record sources and revisions. Use null/HOLD for unconfirmed design inputs.
2. Keep authorized project documents in private storage. Build a model with stable facility IDs, engineering geometry, phase/status and source provenance. Do not transfer reference-specific geometry or criteria to unrelated sites.
3. Current engine supports rectangular sites, circular tanks and axis-aligned rectangular footprints. Irregular boundaries, rotated features, nested assemblies, railway and road networks and alternative measurement features require separate CAD development/review.
4. For each applicable engineering rule, record controlled edition, clause/table/cell/note, applicable conditions, measurement basis and minimum. Never infer minimum clearances from visual examples. Distinguish design verification from statutory compliance; resolve unknown criteria as HOLD.
5. Generate deliverables from actual model geometry. Return available SVG and CSV for the current engine; state explicitly when editable CAD, professional sheet and schedules cannot be generated. Use the checklist to report PASS/FAIL/HOLD/NOT_APPLICABLE based on evidence, not intention.
6. For multiple parcels or detailed views, maintain one canonical coordinate model, explicit corridor geometry, a sheet manifest, and linked facility/clearance/land schedules. Check wind and zoning source provenance; do not derive dimensions from NTS overview sheets. Report unmet multi-area requirements as HOLD or unsupported.
7. Review the drawing at intended paper size against the benchmark, including facility representation, line hierarchy, annotations and schedule consistency. Report drawing limitations, FAIL and HOLD entries, and require independent multidisciplinary review before issue. Keep generated project drawings at engineering draft status.

## Mandatory normal vehicular access (owner-specific design requirement)

For this owner's marketing-terminal layouts, provide exactly one dedicated normal ENTRY and one dedicated normal EXIT, with separate stable IDs and physically separate clear openings in the boundary wall and fence. Do not use a combined ENTRY/EXIT label or count an emergency-only gate as a normal exit. Do not treat this owner requirement as a universal OISD rule. Determine independently whether additional emergency access/escape is required, and record HOLD if the controlled basis is unavailable. Escalate any conflict rather than suppressing emergency access.

- Model each gate role, opening endpoints on the surveyed boundary, clear width, approach-road geometry, traffic direction, and connection to the internal road network. Distinguish the legal plot limit from the physical wall/fence; preserve the closed land polygon for area calculations. Do not draw the physical wall or fence across a gate opening.
- Use approved external road tie-ins, gate widths, design vehicle, turning/swept-path requirements and security arrangements. If not provided, use null/HOLD, or explicitly identified illustrative assumptions for a concept-only example. Show entry/exit arrows, dimensioned clear openings, access labels, and connecting roads on the CAD drawing.
- Validate gate counts, unique IDs, positive widths, non-overlapping openings, actual boundary crossings, continuous road geometry and route to loading/parking. Verify directed route, gate queueing and conflict-free truck/fire tender circulation separately; network connectivity alone is not proof of traffic feasibility.
- Run `scripts/access_checks.py`'s `validate_access` for the two-normal-gate concept where no additional vehicle crossing is modeled. This prototype checker does not support additional emergency gates or multiple parcels and is not a regulatory validator. If emergency access is required or a more complex topology applies, extend the model/checker before claiming PASS.
- `scripts/generate_terminal_cad_demo.py` is an executable fixed-geometry A0 CAD example with nine product tanks and two separate normal gates. It is not a general-purpose input-driven layout generator. Keep project-specific geometry and controlled rules independently reviewed.
