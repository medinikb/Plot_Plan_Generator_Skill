# V4.2.0 test results

- 115/115 unittest discovery tests passed (9 new policy tests).
- Reflow executed on all three actual V4.0 full A0 source DXFs. Each output has one populated paper layout, one PDF page, exact native model attributes and exact non-viewport paper attributes preserved. All eight panel groups present.
- A1 explicit request for Option B refused with nonzero exit; no output DXF generated. Continuation requests rejected by both recommendation APIs and active adapter.
- Full panel area screen at existing model scale and existing panel sizes rejects A3, A2 and A1 for all three terminal examples. This is not proof against a future denser panel arrangement or regenerated approved scale. A0 full sheet verified.
- Drafting and PDF grid audits passed. Full engineering checks remain HOLD; no site geometry reoptimization or new safety approval. A0 B/C still have low plan viewport utilization. Generic smaller native-sheet assembly remains outstanding.
- Re-exported PDF previews visually inspected at whole-sheet scale; physical printing, font substitution and model annotation review remain open.

|Option|Sheet|Pages|Scale|Native dimensions|Paper texts|DXF errors|Paper text collisions|
|---|---|---:|---:|---:|---:|---:|---:|
|A|A0 landscape|1|1:1000|120|247|0|0|
|B|A0 landscape|1|1:1250|121|247|0|0|
|C|A0 landscape|1|1:1250|122|247|0|0|
