# V3.7.0 scale-correct grid

- Coordinate grid is native LINE geometry on GRID, BYLAYER PP_DOT, RGB 160/160/160, 0.13 mm weight, 50 m demo spacing (project spacing governs).
- PP_DOT paper pattern: 0.25 mm short mark and 2.0 mm gap. A short mark rather than zero-length dot ensures visibility in DXF and PDF.
- Single-scale model: linetype scale equals scale denominator on model PP_* entities, global LTSCALE=1 and PSLTSCALE=0. Paper legend scale=1. For multi-scale viewports review separately.
- Apply before save. Check DXF after reopen and verify exported vector strokes. Use prepare_export on an in-memory reopened DXF only, never save that export copy. Ezdxf renderer applies viewport compensation differently from native CAD.
- Corrected V3.6 demonstration drawings preserve facility geometry and native dimension measurements. Actual AutoCAD display and physical print are not verified. All engineering HOLDs persist.
