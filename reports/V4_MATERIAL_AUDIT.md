# V4 material audit: V3 shading and window groups against the photos

**Main correction:** the 16 V3 "inclined glass louvers" do not exist. Enlarged photo 1 shows open top-hung window sashes there. The real shading is opaque.
V3 counts are from `eh_model_v3.json`; the V3 IFC holds 19 `IfcShadingDevice` (16 `LV-*`, 3 `TR-*`) and 41 `IfcWindow` (40 `G-*`, 1 skylight).

## Shading

| V3 group | V3 material | What the photos show | V4 class and material |
|---|---|---|---|
| `LV-L1-*`, `LV-L2-*` (16) | `glass_louver` | Not shading. Open sashes of the lower window tier, with frame and stay arms | **Removed.** `EX-SASH-*`: 394 `IfcWindow` sashes, `glass_clear` + `alu_dark` (SE) or `alu_frame` (NW), role glazing (frame: envelope) |
| `BR-*` (16) | `steel` | The "V-brackets" are sash edges and stay arms | **Removed**; stay arms are part of the sash frames |
| `TR-L1-1`, `TR-L2-1` (2) | `render_white` | Slab-edge ledge above the glazing, white soffit | `EX-LEDGE-*` (16 on SE, 3 thin ones on NW) `IfcShadingDevice`, `white_shelf_concrete` |
| `TR-RF-2` (1) | `render_white` | Roof eave with white soffit and fascia | `EX-EAVE-*` (11) `IfcShadingDevice`, `white_shelf_concrete` |
| Not in V3 | - | Thinner grey shelf at the transom, all storeys | `EX-SHELF-*` (32) `IfcShadingDevice`, `grey_shelf_metal` |
| Not in V3 | - | White ledge under the lower tier | `EX-SILL-*` (32) `IfcShadingDevice`, `white_shelf_concrete` |

The NW shelves and sill ledges are thin lines in the images; their 0.10-0.15 m depth is INFERRED.
Whether ledges are concrete or clad metal cannot be told from the photos. The keys describe colour and opacity, not a tested material.

## Windows and glazing

| V3 group | V3 material | What the photos show | V4 class and material |
|---|---|---|---|
| `G-*` SE (23) and NW (9) | `glass`, one sheet per run | Two tiers: tall fixed panes over operable sashes | `EX-GLZ-*` (32) fixed panes and `EX-SASH-*`, `IfcWindow`, `glass_clear`; `EX-FRAME-*` (32), `alu_dark` on SE, `alu_frame` on NW |
| `G-*` SW (3) | `glass`, three equal strips | L2 slot; L1 wide pane and offset low pane; one dark L0 strip, which the tour shows to be four openings with solid wall between | `EX-SWGL-*` (7) `IfcWindow`, `glass_clear`; `EX-SWFR-*` (7), `alu_dark`; `EX-SW-DARK-PANEL-L0`, opaque `alu_dark`, INFERRED |
| `G-L0-S01` porch back (1) | `glass` | Solid render with beige dado | **Removed.** `EX-WALL-L0-PORCH-BACK`, `white_render`; `EX-DADO-PORCH-*`, `dado_beige` |
| `G-*` loggia (2) | `glass` | Solid back wall with one dark door | **Removed.** `EX-WALL-*-LOGGIA-BACK`, `white_render`; `EX-DOOR-*-LOGGIA` |
| `G-L0-S14` undercroft (1) | `glass` | Only shadow from outside; the tour shows a V-shaped glazed corridor tip with white frames | `EX-TIP-GLASS-*`, `EX-DOOR-NE-*` in `glass_clear` + `door_white`; `EX-WALL-L0-UNDERCROFT-SE/-NW`, `white_render`, INFERRED |
| `G-L0-S07` SE bay (1) | `glass` | Glazed screen with tall vertical frames | `EX-BAY-GLASS-*`, `EX-BAY-FRAME-*` (2 + 2) `IfcCurtainWall`, INFERRED |
| `FR-*` (40) | `alu` | Dark slender frames on SE, light on NW | `alu_dark` / `alu_frame`; one mesh per run, separate from glass and shading |
| `LW-SKYLIGHT` (1) | `glass` | Not resolved in the drone views | Owned by the interior file. The exterior cuts the roof at its three openings; the light strips seen from the drone are the same skylights |

Glass type, tint, coating and U-value cannot be read from any image. `glass_clear` is a display key and must not be used as energy evidence.

## Other envelope groups

| V3 group | V3 material | What the photos show | V4 material |
|---|---|---|---|
| `BX-*`, `CL-*` SW cladding (15) | `cladding_grey` | Smooth grey-blue metal panels with joints; white fields recessed | `grey_metal_panel` on `white_render` |
| NW walls and parapets (12) | `panel_white` | Plain light spandrels; no panel joints resolved | `white_render` |
| `RF-VOLUME` (1), `RF-OVERRUN-*` (2) | `roof_light`, `render_white` | No single raised volume: two equipment clusters, and low light strips now treated as skylights (interior file) | `equipment_grey`; brown-beige `roof_membrane`, three stepped planes ESTIMATED |
| `SIGN-SW` (1) | `sign_black` | Dark letters on the L1 white field | `lettering_black` |
| `SIGN-NE` (1) | `sign_black` | A dark strip; text not legible | `lettering_black`, plain strip without wording |

Pale blinds behind about half of the upper panes are `EX-BLIND-*` (30), opaque `blind_white`, role finish; which panes have them is ILLUSTRATIVE.
The SW entrance is a glazed folding screen (`EX-DOOR-SW-PORCH-*`, `door_white` + `glass_clear`), not the opaque leaf of the earlier V4 version.
The colours of `alu_dark`, `blind_white` and `roof_membrane` are defined in `assemble_ifc.py`.

Open sashes are labelled ILLUSTRATIVE because their open state is a snapshot; the sashes themselves are IMAGE-DERIVED.
`exterior.py` asserts on every build that no glazing material occurs in shading.
