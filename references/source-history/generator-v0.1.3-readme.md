# Marketing Terminal Plot Plan Generator

Generate a scaled draft layout and a clearance register from measured coordinates. The starter lets a layout engineer revise a footprint, redraw the sheet, and see which entered checks changed. A reviewer can trace each result to the source reference recorded with that check.

![Preview of the fictional marketing terminal drawing](examples/output/preview.png)

The [scaled A3 example](examples/output/plot-plan.svg) uses fictional geometry and criteria at 1:1000. The [example review](examples/output/review.csv) includes a pass at the threshold, a failed separation, and a pending criterion.

## Run the example on Windows

You need Python 3.10 or newer. The generator uses Python's built-in libraries and runs locally without an account or API key.

Open PowerShell in this folder and run:

```powershell
py .\skills\plot-plan-generator\scripts\generate.py .\examples\demo.json --out .\out
Invoke-Item .\out\plot-plan.svg
Invoke-Item .\out\review.csv
```

On macOS or Linux, use `python3` in place of `py` and forward slashes in the paths.

## Use it on a project

1. Copy `examples/demo.json` into the local `private/` folder. Replace the example site and facilities using the approved survey and equipment footprints. Put unknown facility geometry in the file as `null`.
2. Set the paper and scale. The sheet has physical dimensions in millimetres and supports landscape A4, A3, A2 and A1. For example, 50 m on the ground is 50 mm on paper at 1:1000. If the plan will not fit, the generator stops and asks for a larger sheet or denominator.
3. Enter the minimum and source for each applicable pair. For OISD checks, record the edition, clause, table, cell and governing note in `source`. Use `null` for an unresolved minimum. Omit checks that do not apply.
4. Run the same command with your private JSON path. Open the SVG in an SVG-capable drawing tool or browser. For a PDF or paper copy, choose the stated paper size, 100% or actual-size output, and disable fit-to-page. Measure the printed scale bar to verify the export.
5. Open the CSV and review the mandatory project checks and any geometry findings. A **PASS** means that particular measurement met the entered limit. **FAIL** means it fell short or the check found a boundary overrun or overlap. **HOLD** means a footprint or minimum is missing. A successful command means the files were written, even when the register has failures or holds.

### What to enter

| Field | Meaning |
|---|---|
| `schema_version` | Set this to `1`. |
| `coordinate_reference` | Describe the local coordinate system. Positive x points right and positive y points up, aligned to engineering north. |
| `site` | Rectangular boundary. Use its lower-left corner in metres and its width and height. |
| `facilities` | Stable ID, label, type, and geometry. Tanks use centre coordinates and diameter. Other footprints use a lower-left corner, width and height. Use `null` for unknown geometry. |
| `checks` | Two known IDs or a facility and `SITE`, entered minimum in metres, `nearest_edges` measurement basis, and source reference. |

Supported facility types are `tank`, `process`, `logistics`, `utility`, `building`, and `road`. Model each as a separate footprint. For a boundary overrun the reported negative value is the largest overrun along an axis. Negative pair values flag overlap and should be treated as diagnostics. The CSV retains the calculation precision.

## Repository guide

| File or folder | Purpose |
|---|---|
| `skills/plot-plan-generator/SKILL.md` | Gives a coding assistant the input and review workflow. |
| `skills/plot-plan-generator/scripts/generate.py` | Checks the input, calculates distances, draws the sheet, and writes the register. |
| `examples/demo.json` | Editable example with all coordinates and criteria in metres. |
| `examples/plot-plan.schema.json` | Input field definitions for editors with JSON Schema support. |
| `examples/output/` | A ready-to-view example sheet and its register. |
| `tests/` | Command-line checks for scaling and geometry. |

Run the tests with `py -m unittest discover -s tests -v` from this folder.

## Sharing and next version

The folder can serve as the root of a GitHub repository. Use the example for demonstrations. Keep authorized project data in `private/` and project outputs in `out/`. Those folders are ignored by Git. Choose visibility and a license with the organization before distributing the source.

This first version handles one sheet, a rectangular site, circular tanks, and axis-aligned rectangles. It flags footprint overlaps, so place nested envelopes such as dykes and tank groups in a separate review workflow. Actual terminal work needs irregular boundaries, rotated footprints and a measurement point for each loading bay. The next version can add those, followed by CAD import/export and a controlled, independently verified OISD rule library. Dyke capacity, vehicle movements, firewater coverage and regulatory approval require their own engineering checks.

## Version 0.1.1: professional reference context

The agent skill now incorporates visual drafting requirements from owner-supplied Siliguri Marketing Terminal and Panchgram plot plans. See `skills/plot-plan-generator/references/terminal-drafting-benchmark.md` and `professional-acceptance-checklist.json` in the same references directory. The benchmark PDFs are not redistributed; supply authorized copies locally if needed.

This is a reference-context and acceptance-criteria update, **not** an upgraded CAD engine. All existing runtime limitations and v1 schema remain unchanged. The professional acceptance checklist describes future capability, not automated rule coverage.

## v0.1.2 Jogighopa reference enhancement

Adds multi-parcel, connecting-corridor, linked overview/detail sheet, wind rose, licensed/de-licensed zoning, underground storage and focused clearance reporting requirements. See `skills/plot-plan-generator/references/jogighopa-multi-area-benchmark.md` and the updated professional acceptance checklist. These are target requirements, not implemented CAD functionality. The original engine and v1 input schema remain unchanged. Company reference PDFs are not redistributed.

## v0.1.3 - dedicated normal entry and exit

Adds an owner-specific access requirement, two acceptance checks, an executable fixed-geometry CAD demonstration and a reusable concept geometry checker. The original SVG engine and schema remain unchanged.

Install Python dependencies: `python -m pip install ezdxf shapely pymupdf`

Run the illustrative nine-tank CAD demo from the repository: `python skills/plot-plan-generator/scripts/generate_terminal_cad_demo.py`

Outputs are created alongside that script (DXF, PDF, PNG, model JSON, clearance CSV and access review JSON). Model geometry is in mm in CAD; the JSON uses metres. Gate widths of 8 m and locations are assumptions. Emergency access, external road approval and swept path remain HOLD. This is a fixed example, not a general input-driven CAD engine.

Run all tests: `python -m unittest discover -s tests -v`.
