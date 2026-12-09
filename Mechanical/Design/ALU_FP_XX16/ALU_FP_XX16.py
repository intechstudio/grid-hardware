import os
import sys

_design_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _design_dir not in sys.path:
    sys.path.insert(0, _design_dir)

from ALU_FP_BASE.ALU_FP_BASE import (
    PATTERN_SPACING,
    build_base_plate,
    cutGlobalPositioningPins,
    cutPotmeterAndLed,
    led_window_cutouts,
    lightpipe_bump_dia,
    lightpipe_bump_position,
)

pattern_spacing = PATTERN_SPACING

# PO16's per-channel grid layout (4x4), as absolute mm positions.
po16_x_offsets = tuple(x * pattern_spacing for x in (-1.5, -0.5, 0.5, 1.5))
po16_y_offsets = tuple(y * pattern_spacing for y in (-1.5, -0.5, 0.5, 1.5))

window_cutouts = led_window_cutouts(po16_x_offsets, po16_y_offsets)

base = build_base_plate(pattern_spacing=pattern_spacing, extra_cutouts=window_cutouts)
r = base.r
up_thickness = base.up_thickness

r = cutGlobalPositioningPins(r, po16_y_offsets, pattern_spacing, lightpipe_bump_position(), lightpipe_bump_dia())

wp = r.faces(">Z").workplane()
for col_offset in po16_x_offsets:
    for row_offset in po16_y_offsets:
        wp = cutPotmeterAndLed(wp, col_offset, row_offset, up_thickness)
r = wp


show_object(r, name="ALU_FP_XX16-BASE")
