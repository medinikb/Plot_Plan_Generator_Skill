# Project colour drafting profile (proposed)
- Use the same semantic RGB palette for all alternatives. No yellow outlines, fills, annotations or legends. Use white paper and dark, high-contrast linework.
- Use colour for recognition, not engineering status; retain all facility tags and physical boundary line types. Legal limits remain distinguishable from physical walls and fences by line type; retain gate openings.
- Boundary wall and plot limit: dark red, 0.70 mm nominal. Road edge: slate grey, 0.50 mm nominal; keep road interior unfilled. Grey dotted coordinate grid RGB 160,160,160, 0.13 mm.
- Use coloured outlines only. All tank, road, dyke, building and utility interiors must remain unfilled. Never generate area hatches, solid shading, or *_FILL layers. Retain normal drafting symbols, arrowheads and internal linework. Keep dyke walls as brown outlines. Preserve black annotations and native dimensions.
- See colour_palette.json for exact RGB hex values. Include a colour legend on every sheet. Check a printed colour proof and monochrome proof before formal issue.
- apply_colour.py is a postprocessor for the supplied A/B/C demonstration DXFs and model JSON files. It is not a generic facility classifier; generalize category assignment from canonical facility IDs before applying to other projects.
- Engineering geometry is unchanged in this visual revision. Regulatory and operational holds remain. Verify AutoCAD draw order and plot settings independently.

V3.5.0: native lineweight is governed by DXF_DRAFTING_PROFILE.json, independent of colour. Colour pass must not override text hierarchy or lineweights; reapply install and audit.
