import os
import sys

_design_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _design_dir not in sys.path:
    sys.path.insert(0, _design_dir)

from ALU_FP_BASE.ALU_FP_BASE import (
    BUTTON_SPACING,
    PATTERN_SPACING,
    build_base_plate,
    cutButton,
    cutLipRecess,
)

pattern_spacing = PATTERN_SPACING

# Same grid position pattern as PO16 (4x4), as absolute mm positions.
bu16_x_offsets = tuple(x * BUTTON_SPACING for x in (-1.5, -0.5, 0.5, 1.5))
bu16_y_offsets = tuple(y * BUTTON_SPACING for y in (-1.5, -0.5, 0.5, 1.5))

base = build_base_plate(pattern_spacing=pattern_spacing)
r = base.r
up_thickness = base.up_thickness

r = cutLipRecess(r, base.mag_x, base.mag_y)

wp = r.faces(">Z").workplane()
for col_offset in bu16_x_offsets:
    for row_offset in bu16_y_offsets:
        wp = cutButton(wp, col_offset, row_offset, up_thickness)
r = wp


show_object(r, name="ALU_FP_BU16-BASE")
