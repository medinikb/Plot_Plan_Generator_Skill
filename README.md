# Plot Plan Generator

**Version 4.9.0 | Industrial engineering layout and native CAD drafting**

A Python-based engineering toolkit and AI-agent skill for developing, comparing and validating industrial plot plans for petroleum marketing terminals, tank farms, refineries, process plants and utility installations.

The toolkit combines engineering-rule screening, facility and road geometry, land utilization analysis, controlled CAD drafting and automated study validation. It is intended for conceptual engineering and preliminary layout development.

## Key capabilities

| Capability | Description |
| --- | --- |
| Project-specific design basis | Facility inventory, tank dimensions and capacities, survey boundaries, external approaches and exclusion zones |
| Three-option studies | Common-scope comparison of materially different engineering layouts |
| Engineering screening | Selected OISD separation rules, dyke containment calculations, facility access and documented engineering HOLDs |
| Road network design | Native tangent junction geometry, shared corridors, intermediate roads and redundant-road screening |
| Land utilization | Calculated rear future development area and percentage, without a fixed reserve target |
| Native CAD drafting | Editable DXF geometry, dimensions, controlled lettering, lineweights, dotted grids and document-control panels |
| Drawing sheet selection | A-series format recommendations with a mandatory single-sheet requirement for each alternative |
| Study validation | Inventory and boundary consistency, selected CAD quality checks, engineering reports and file hashes |

The layout workflow is agent-assisted. A project-specific placement model and native CAD adapter are currently required for new projects.

## Engineering workflow

```mermaid
flowchart TD
    A[Project inputs and design basis] --> B[Applicable engineering requirements]
    B --> C[Three alternative facility and road layouts]
    C --> D[Engineering screening and optimization]
    D --> E[Native DXF generation and PDF plotting]
    E --> F[Three-option study audit]
    F --> G[Comparative assessment and independent review]
```

Engineering safety and mandatory access requirements take precedence over land and infrastructure optimization. A failed engineering check must not be concealed by a drawing quality pass.

## Getting started

Clone the repository and install the dependencies in a Python environment:

```bash
git clone https://github.com/medinikb/Plot_Plan_Generator_Skill.git
cd Plot_Plan_Generator_Skill
python -m pip install -r scripts/requirements.txt
```

Before starting a project, read:

- [AGENTS.md](AGENTS.md): execution contract for AI agents.
- [SKILL.md](SKILL.md): engineering and drafting workflow.
- [Release gate standard](references/RELEASE_GATE_STANDARD.md): required inputs, deliverables and validation criteria.

Use the repository with a Python-capable engineering workflow or AI agent that can execute the actual modules and create native CAD files. Access to the repository alone does not execute the software.

## Project inputs

Prepare and independently freeze the project design basis before developing alternatives.

| Input | Required information |
| --- | --- |
| Facility register | Unique IDs, services, quantities, dimensions and provisional design inputs |
| Storage inventory | Tank and vessel dimensions, capacities, service classifications and applicable design data |
| Site geometry | Surveyed boundary or explicit land constraints, coordinate system and orientation |
| Access | Normal and emergency approaches, gate locations and operating requirements |
| Restricted areas | Pipeline ROW, existing assets, no-build zones and other known exclusions |
| Engineering basis | Applicable standards, owner requirements and approved design assumptions |

Missing information must be recorded as provisional or on HOLD. Do not substitute historical examples for current project data.

## Generate and validate a study

1. Prepare `frozen_basis.json` from the current project inputs.
2. Develop three materially different engineering models using the same approved facility scope and site constraints.
3. Execute the applicable engineering, road geometry, future-land and CAD modules through a project-specific adapter.
4. Export an editable DXF and corresponding single-sheet PDF for each option.
5. Execute the study audit and independently review the plotted drawings.

The expected input structure for the audit is:

```text
frozen_basis.json
deliverables/
  A/
    engineering_model.json
    Option_A.dxf
    Option_A.pdf
  B/
    engineering_model.json
    Option_B.dxf
    Option_B.pdf
  C/
    engineering_model.json
    Option_C.dxf
    Option_C.pdf
```

Run the current-project audit:

```bash
python scripts/study.py audit --basis frozen_basis.json --out deliverables
```

The audit recalculates selected engineering checks, verifies the three-option drawing packages and writes `study_gate.json`, `comparison.csv` and fresh engineering reviews. This command validates existing models and CAD outputs; it does not independently generate facility positions.

## Deliverables

A complete preliminary layout study should include:

- Three editable native DXF drawings and their corresponding single-sheet PDFs.
- Structured engineering models and the frozen project design basis.
- Facility, tankage, dyke capacity and selected safety-distance schedules, where applicable.
- Detailed engineering screening reports and unresolved HOLDs.
- Calculated land utilization, road quantities and rear future development area.
- Comparative engineering and economic assessment, with an evidence-based recommendation where justified.
- CAD audit reports and actual execution logs.

Cost estimates, routed piping quantities and operational performance must be supported by project-specific evidence. Geometric proxies must be clearly identified.

## Repository structure

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Agent execution and delivery requirements |
| `SKILL.md` | Engineering workflow and active drafting rules |
| `scripts/study.py` | Three-option study audit and private benchmark entry point |
| `scripts/oisd_review.py` | Engineering-rule screening and reports |
| `scripts/future_land.py` | Residual rear land calculation |
| `scripts/block_access.py` | Independent facility block and access screening |
| `scripts/shared_corridor.py` | Redundant parallel-road screening |
| `scripts/road_economy.py` | Supported road-network optimization |
| `scripts/road_junction.py` | Native road junction geometry |
| `scripts/road_network_integrated.py` | Integrated native road geometry |
| `scripts/drafting_profile.py` | CAD typography, lineweights and drafting audit |
| `scripts/schedule_layout.py` | Editable schedule formatting |
| `scripts/controlled_title_block.py` | Document-control and title-block layout |
| `scripts/grid_profile.py` | Dotted coordinate grid and plot verification |
| `scripts/select_sheet.py` | Drawing size and orientation recommendation |
| `references/` | Engineering standards, rule definitions and source traceability |
| `examples/` | Illustrative models and regression fixtures |
| `tests/` | Automated regression tests |

Historical examples are diagnostic fixtures, not general-purpose project generators or approved engineering layouts.

## Testing and reproducibility

Run the regression suite:

```bash
python -m unittest discover -s tests -v
```

The documented V4.9.0 release validation records **176 passing regression tests** and automated CAD screening of three historical benchmark drawings. See [release test results](TEST_RESULTS_V4.9.md) for the execution details and unresolved engineering findings.

An optional reproducibility benchmark is supported when authorized private models, the original survey and the associated adapter are available separately:

```bash
python scripts/study.py benchmark --survey original_survey.pdf --models private_benchmark --out benchmark_output
```

This command reproduces historical drawing geometry for regression testing. It is not a substitute for a current-project layout study.

## Engineering assurance and limitations

- Selected OISD rules are implemented; exhaustive statutory rule coverage and independent applicability verification remain necessary.
- General autonomous placement, unrestricted road routing and a complete arbitrary-project CAD exporter are under development.
- Smaller-format native sheet assembly, full model-space annotation and dimension-block interference checks, vehicle swept paths, hydraulic design, drainage and detailed cost optimization require additional verification.
- A successful automated CAD audit does not establish engineering feasibility, statutory compliance or construction approval.
- Preliminary drawings and engineering HOLDs require review by appropriately qualified personnel before use for detailed design or statutory submission.

## References and data governance

Engineering source traceability is maintained in the [project resource register](references/PROJECT_RESOURCE_REGISTER.json) and the applicable reference standards. Use authorized, controlled copies of current engineering standards and project documents.

Keep restricted surveys, facility registers, proprietary drawings and private benchmark inputs outside public repositories unless publication is authorized.

---

**Plot Plan Generator | Version 4.9.0**  
Engineering layout development, native CAD drafting and traceable study validation.
