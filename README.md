# Plot Plan Generator V4.9.0: reproducible native CAD and study audit

**Start here.** Read AGENTS.md, SKILL.md and references/RELEASE_GATE_STANDARD.md. Install: `python -m pip install -r scripts/requirements.txt`. The authoritative command for a current three-option study audit is:

```bash
python scripts/study.py audit --basis frozen_basis.json --out deliverables
```

The separate private benchmark can be regenerated with:

```bash
python scripts/study.py benchmark --survey original_survey.pdf --models private_benchmark --out benchmark_output
```

These commands have different purposes: the first audits actual new-project models and CAD; the second reproduces historical Singimari drawing quality from its private inputs. Neither is a general autonomous placement engine. The historical README follows for retained module descriptions; old example routes are diagnostic only. All engineering approvals are independent.

---

# V4.8.0 update: scope-driven land and calculated future development
No fixed future reserve. Supply actual land polygon, frontage, current facility inventory and road geometry. Run `python scripts/future_land.py model.json --report future.json --updated-model revised.json` after placement. The new module computes gross rear residual; no default 30% or silent land enlargement. All required safety/access and single-sheet rules remain. See `references/REAR_RESERVE_RAIL_STANDARD.md` and `TEST_RESULTS_V4.8.md`. The historical fixed-inventory demos are test fixtures only, not a generic solver.

# V4.7.1 update
Mandatory ETP access screening added. See SKILL.md and references/BLOCK_ACCESS_STANDARD.md. 158 discovery tests passed.

# V4.7.0 functional block access
Mandatory access before road minimization. See `references/BLOCK_ACCESS_STANDARD.md`, `scripts/block_access.py`, `TEST_LOG_V4.7.txt`. Singimari Rev05 is rejected by the new check; no revised full-site CAD is claimed.

# V4.6.0 shared corridor update
See `references/SHARED_CORRIDOR_STANDARD.md` and `scripts/shared_corridor.py`. The earlier V4.0 seeds intentionally fail the new owner gate. See test log.

# V4.5.0 road economy update
See `references/ROAD_ECONOMY_STANDARD.md` and `scripts/road_economy.py`. Existing safety HOLDs remain.

# V4.4.0 update: project-resource engineering and CAD QA

See `references/RESOURCE_ENGINEERING_STANDARD.md`, `references/PROJECT_RESOURCE_REGISTER.json` and `TEST_RESULTS_V4.4.md`. New executable review is integrated in `oisd_review.py`; the historical source references below remain for provenance only.

# V4.3.0 update: dedicated emergency exit

Three gates mandatory for new terminal layouts. See `references/EMERGENCY_ACCESS_STANDARD.md`. Existing two-gate concepts require redesign.

# V4.2.0: mandatory complete single-sheet output
Read `SKILL.md` and `references/ADAPTIVE_SHEET_STANDARD.md`. No continuation sheets. The active V4 terminal adapter retains full A0 landscape sheets at the existing scale. `python scripts/adaptive_sheet.py INPUT.dxf --out OUTPUT` requires exactly one complete populated layout and exports one PDF page. `scripts/select_sheet.py` recommends smaller formats only for complete supplied information envelopes; native assembly and review still required. `demo_v40.py --render` defaults to mandatory one sheet. Historical versions below are provenance only.

# V4.0.0 adaptive road topology and land optimization
Read SKILL.md and references/ADAPTIVE_TOPOLOGY_STANDARD.md. Reproduce selected A/B/C drawings with `python scripts/demo_v40.py --option A --out output/A --render --params examples/terminal_v40_parameters.json` (repeat B/C). Local search: `python scripts/optimize_adaptive_demo.py --seeds examples/terminal_v40_seeds.json --out output/search`. All candidates remain engineering HOLD.

# V3.9.0 controlled right-hand title block
Read `SKILL.md` and `references/CONTROLLED_TITLE_BLOCK_STANDARD.md` first. Retains prior plan and schedule template; changes only paper-space information column. `python scripts/revise_title_block.py SOURCE_DIR OUT_DIR` revises the V3.8 A/B/C drawings. For fresh study generation: `python scripts/demo_v36.py --option A --out output/A --render --params examples/terminal_v36_parameters.json` (repeat B/C). Generic column API: `controlled_title_block.draw`. Existing engineering holds and source-control restrictions remain. Run `python -m unittest discover -s tests -v`.

# V3.4.0 rear reserve and railway alternatives

Read `SKILL.md` and `references/REAR_RESERVE_RAIL_STANDARD.md`. Historical V3.4 fixed reserve policy superseded by V4.8; 50-wagon comparison applies only to its illustrative design basis. The inherited fixed demo cannot produce new compliant geometry. Run all three test commands below. No new drawings in this release.

# V3.3.0 rear product-tankage upgrade

Read SKILL.md and references/REAR_TANKAGE_STANDARD.md. Every new marketing-terminal option places product dykes behind all current non-product facilities. Run `python -m unittest discover -s tests -v` for rule tests. The old fixed-topology optimization command intentionally rejects the historical layout; new candidate geometry is required. No revised CAD drawings are included.

# V3.0.0 engineering-first upgrade

Run `python scripts/oisd_review.py examples/oisd_engineering_demo_B.json --out output/engineering-B --require-feasible`. Exit 2 is expected for the rejected demonstration. Run `python scripts/generate_option_demo.py --option B --out output/B --screen-only` to generate a CAD geometry and the engineering reports directly from that model. To generate diagnostic A0 colour drawings for all three, use the existing `run_colour_options.py`; outputs are not feasible options. Read `references/OISD_ENGINEERING_STANDARD.md`. No source PDFs redistributed. The older 118 copy is not current.

# Combined Plot Plan Generator & Drafting Skill v2.3.1

Single installable skill, combining generator v0.1.3 + drafting v1.2 + Rev 04 grey dotted CAD demo with integrated tangent roads. Read SKILL.md first. No internal reference PDFs or verified OISD numeric rulebook included.

## Install
Extract the `plot-plan-generator` folder to your Codex/Claude skills location (use one skill, not both old skills). For ChatGPT Projects upload SKILL.md and the relevant references individually; upload ZIP for extraction where code execution is available. Keep relative paths.

## Run from skill root
```
python -m pip install -r scripts/requirements.txt
python scripts/generate_terminal_cad_demo.py --out output/cad-demo
python scripts/sheet_template.py output/a0_scaffold.dxf
python scripts/road_junction.py examples/t_junction_input.json output/t_junction.dxf
python scripts/reference_checks.py examples/reference_register_demo.json --output output/reference_report.json
python scripts/audit_dxf.py output/cad-demo/marketing_terminal_A0.dxf --output output/cad-demo/strict_audit.json
python scripts/verify_integrated_demo.py output/cad-demo
python scripts/generate.py examples/demo.json --schematic-only --out output/schematic
python -m unittest discover -s tests -v
python scripts/test_road_junction.py
python scripts/test_reference_upgrade.py
```
Create `output/` before running standalone modules (the CAD demo creates it). See TEST_RESULTS.md for the actual audit results and remaining visual/engineering checks. The road module generates local junctions; road_network_integrated.py stitches the explicit orthogonal demonstration network. Assumed R6 m kerb and R12 m centreline bend radii are not approved values. Vehicle swept paths and facility driveway interfaces remain holds. The scaffold is not a finished drawing. Native dimensions in the prototype are not confirmed associative; regenerate after geometry edits.

## Precedence
Law and approved safety/project requirements first. For new owner layouts require separate one normal entry and one normal exit, and grey dotted grid; reconcile conflicts explicitly. Additional emergency access must be evaluated independently. Preserve authorized existing geometry. Historical source instructions are retained for provenance only. Current active instructions are SKILL.md and top-level references.

Rev 04 adds native road-width dimensions at every link, including two coincident approach/gate widths; independent exported-DXF checks verify edge alignment and coverage.

## Three-option land optimization workflow
Read `references/LAYOUT_OPTION_STANDARD.md`. A new layout study must explore distinct arrangements on a common frozen basis, screen hard constraints, compare land and other measured objectives and provide three separately validated CAD deliverables or explicitly report any shortfall. The executable comparison module does not generate CAD or certify safety. Run the synthetic example:
```
python scripts/compare_layout_options.py examples/option-study-demo.json --synthetic-demo --out output/option-study-demo
python -m unittest discover -s tests -v
```
Candidate registers use metre-coordinate polygons, the same facility IDs and approved footprint areas, developed envelopes, optional reserve and evidence records. See the example. Keep missing cost and engineering evidence as HOLD. The bundled fixed CAD drawing remains the inherited Rev 04 reference; the synthetic study is not three engineering drawings.

## Mandatory colour drafting profile (V2.3.1)
Use `references/COLOUR_STANDARD.md` and `references/colour_palette.json` for every plot plan and each alternative. No yellow in visible linework, hatch, text or legend. White paper, dark semantic boundaries, unfilled facility interiors (no area hatches, solid fills, shading or background masks for blocks), black dimensions, grey dotted grid. Maintain colour consistency between options. Colour shall not override safety, line-type meaning, geometry, or engineering status. Reconcile the active colour layer profile with CAD_STANDARD.json; base CAD audit is performed before semantic recolouring. After recolouring independently verify geometry, dimensions, category counts, lineweights, palette, plot scale, and absence of model area fills and yellow in exported vector PDF. Inspect each sheet at plotted scale; physical colour proof and AutoCAD plot verification remain required.

For the supplied study-specific A/B/C demonstration run `python scripts/run_colour_options.py --out output/colour-options`. The runner regenerates each candidate CAD drawing, runs the inherited geometry and structural checks, applies the colour postprocessor and runs the additional colour audit. The postprocessor assigns categories from the demo's tags and coordinates, not a generic classifier. For other projects assign semantic categories using canonical facility IDs and review them; never infer an unknown category from colour. The fixed candidate geometries are not a generic optimizer.

## V3.1.0 compaction
See `references/COMPACTION_STANDARD.md`. Install the dependencies from `scripts/requirements.txt`, then run `python scripts/optimize_terminal_demo.py --out output/compact-demo --render`. The three study-specific geometries are dimensionally optimized within fixed orthogonal cell topology, with actual road setback and OISD rechecks. No compliant or globally optimal claim.

## V3.2.0 terminal siting
See `references/TERMINAL_SITING_STANDARD.md`. The V3.2 fixed-topology demo is historical and blocked by V3.3 rear-tankage rules. All engineering approvals remain HOLD.

## V3.6.0 native DXF drafting
See references/DXF_DRAFTING_STANDARD.md. The profile controls native lineweights, fonts, text roles and dimensions in plotted mm. Run the new drafting audit after CAD export; no release with unresolved drafting or engineering holds. `python scripts/drafting_specimen.py sample.dxf --scale 800` produces a standalone test drawing. No V3.4-compliant three-option design generated by this update.

## Mandatory paper-space schedule and annotation clearance (V3.6.0)
Use `scripts/schedule_layout.py` for new native editable schedules and `drafting_profile.audit()` after reopening every DXF. Keep table extents at least 3 mm inside the inner drawing frame; cell content must have at least 3 mm horizontal and 1 mm vertical padding, with vertical centring and a minimum 2.5 mm printed text height. Reject undersized rows, mismatched column widths and overflowing labels; enlarge cells, rearrange panels or increase the single-sheet size, never shrink text below the standard. Use SCHEDULE layer 0.18 mm lineweight. Audit standalone paper-space text extents against plotted straight LINE and LWPOLYLINE segments, including frame and table lines; require 0.5 mm clearance after half stroke thickness. Any detected violation is a drafting FAIL. Retain independent full-sheet review for model-space text versus geometry, dimension-block internals, curved geometry, blocks and font/plot-driver substitution. `scripts/demo_v36.py` is a reproducible study-specific terminal adapter (use `examples/terminal_v36_parameters.json`); all three concepts retain engineering HOLD. No engineering approval is implied.

V3.8.0: Scale-stable grey dotted grid. See `scripts/grid_profile.py`, `scripts/correct_grid_demo.py` and new SKILL.md gate.

## V3.8.0 overall plan road annotation
Road radius callouts are omitted by default; actual road arcs and radius data remain unchanged. For legacy V3.7 overall plans, `python scripts/correct_road_annotations.py SOURCE_DIR OUT_DIR` revises the three A/B/C drawing folders and produces a validation register and combined PDF. All existing engineering holds remain.
