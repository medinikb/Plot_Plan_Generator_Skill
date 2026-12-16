# V4.1.0 actual test results

- 106/106 unittest discovery tests passed (9 new sheet recommendation tests).
- Reflowed the three existing V4.0 native DXFs and exported actual PDFs. A retains A0 landscape 1:1000; B/C use A1 portrait 1:1250 plus linked A1 landscape schedules. No model-space geometry or dimension measurement changes; exact model entity attributes match after reopening.
- All non-control paper panel texts preserved (comparison of source and destination text multisets); revised control block retains previous revision row and adds format revision. No fabricated approval.
- DXF database audit, standalone text overlap, paper text-to-line audit and actual PDF dotted grid checks passed on all three. PDF backend whole-point page size rounding is within 0.36 mm nominal.
- Fresh full Option C execution through demo_v40.py --render generated adaptive_sheet automatically; final summary A1 portrait 2 sheets, 1:1250. Existing engineering review remains HOLD.
- A2/A3 and orientation override tested in general fit recommender; no claim of automated complete A2/A3 terminal drawings. Full arbitrary project panel packing and physical CAD/font/print verification are not implemented/verified.
