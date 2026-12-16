# Plot Plan Drafting Skill v1.2

Reusable agent instructions for professional industrial plot plan drafting. This complements the separate layout generation and OISD engineering compliance skill. It is not itself a complete geometry generator or an official corporate CAD standard.

## Install or use
- Codex / Claude agents supporting local skills: place the entire `plot-plan-drafting` folder under the appropriate skills location for your agent installation. Keep `SKILL.md` at the root of the skill folder and preserve relative paths. Check the agent's current skill-discovery instructions.
- ChatGPT: upload SKILL.md and the reference files individually into the relevant Project or use a ZIP if your environment supports extracting it. Add project instructions to read these files before drafting. Browser availability of script execution depends on the session tools.
- Add approved owner reference drawings, CAD templates, and OISD engineering rulebook separately. Do not substitute reference examples for the actual design basis.

Example request: "Use the plot-plan-drafting skill and the approved site design basis to create an editable A0 DXF and PDF. Use true 1:1 model geometry, native dimensions, approved access gate arrangement, grey dotted grid or approved reference pattern, and a complete title block. Apply the separate approved OISD rulebook. Report unknown inputs and QA evidence; mark the drawing as engineering draft."

## Optional structural audit
Install Python and run from this folder:

```
python -m pip install -r scripts/requirements.txt
python scripts/audit_dxf.py path/to/drawing.dxf --output audit.json
```

A successful structural audit does not approve the drawing. The script expects model-space dimensions and a populated grid for the default complete plot-plan workflow. For a paper-space dimension workflow or an approved layer exception, adapt the audit and record the exception; do not treat that as a drafting failure automatically. The script checks layer name/linetype/lineweight and configured RGB for used layers, but does not check exact dash pattern definition, general colour, nested entities, geometric dimensions or sheet layout. See the QA checklist. If geometry changes, regenerate non-associative dimensions.

## Road connectivity module (new in v1.1)
See `references/ROAD_JUNCTION_STANDARD.md` for mandatory drafting rules and the input contract. Run `python scripts/road_junction.py examples/t_junction_input.json examples/t_junction_demo.dxf` for an isolated, editable T-junction and JSON check record. The examples use illustrative dimensions only. Run `python scripts/test_road_junction.py` for local tests. The complete plot plan still needs network stitching, native dimensions, plotted QA and independent engineering review.

## v1.2 reference-based upgrade
Read `references/SMT_REFERENCE_PROFILE.md` and `references/REFERENCE_REVIEW.md`. Run from the skill root:
```
python scripts/reference_checks.py examples/reference_register_demo.json --output examples/reference_register_demo_report.json
python scripts/sheet_template.py examples/a0_reference_scaffold.dxf
python scripts/test_reference_upgrade.py
```
The example data are synthetic and not SMT survey data. The scaffold contains paper-space zones, placeholder panels, ten schematic legend blocks, layer definitions and a model-space metre dimension style; replace all placeholders and fit the actual viewport. The checker computes land geometry, register counts and declared road interfaces; it does not extract these from arbitrary CAD, perform network stitching or verify engineering design. Use the original road engine for local fillets. `CAD_STANDARD.json` carries the expanded proposed layer dictionary and configurable units. Do not mistake successful synthetic tests for approval of a real drawing.

Register input contract: see `examples/reference_register_demo.json`. `land_nodes` is an ordered list of unique IDs and `[x,y]` coordinates (mm), without repeating the first node; `green_belts_mm` is a list of polygon rings. `tanks` uses individual IDs, unique tags, EXISTING/NEW/FUTURE status and confirmed schedule fields. `road_network` uses objects with outward-facing left/centre/right ports in mm (left/right swap across a join), explicit links, terminal ports, required objects, root and positive approved tolerance. A graph PASS checks declared connections only. The scaffold symbol blocks are schematic legend samples, not scaled facility footprints. MSLTSCALE is an application setting not written as a DXF header by ezdxf; confirm in AutoCAD.
