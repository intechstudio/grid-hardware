import os
import sys

import cadquery as cq

_design_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _design_dir not in sys.path:
    sys.path.insert(0, _design_dir)

from ALU_FP_BASE.ALU_FP_BASE import (
    BUMP0_DIA,
    BUMP0_POS,
    BUMP_TOLERANCE,
    PATTERN_SPACING,
    build_base_plate,
    cutGlobalPositioningPins,
    cutPotmeterAndLed,
    lightpipe_bump_dia,
    lightpipe_bump_position,
    lip_inner_wall as compute_lip_inner_wall,
)

pattern_spacing = PATTERN_SPACING
pot_dia = 8
led_dia = 2.9
led_offset = 8.5

# Grid offsets shared by every per-channel feature below (4x4 layout).
grid_offsets = (-1.5, -0.5, 0.5, 1.5)

# The top-row LED window needs to bridge into the lip recess - computed here,
# before build_base_plate() runs, so it can be cut pre-fillet via
# extra_cutouts instead of as a separate cut against the already-filleted
# plate (which produced a stray sliver face - see cutPotmeter below).
lip_inner_wall = compute_lip_inner_wall()
window_size = led_dia*0.6
window_overlap = 0.3
top_row_y = max(grid_offsets) * pattern_spacing
window_y = max(
    top_row_y + led_offset + led_dia/2,
    lip_inner_wall + window_overlap - window_size/2,
)
window_cutouts = [
    (col*pattern_spacing, window_y, window_size, window_size)
    for col in grid_offsets
]

base = build_base_plate(pattern_spacing=pattern_spacing, extra_cutouts=window_cutouts)
r = base.r
up_thickness = base.up_thickness
down_thickness = base.down_thickness
mag_x = base.mag_x
mag_y = base.mag_y

# ===================== USER INTERFACE ======================== #
bump0_dia = BUMP0_DIA
bump0_pos = BUMP0_POS
bump_tolerance = BUMP_TOLERANCE

bump_position = lightpipe_bump_position()
bump_dia = lightpipe_bump_dia()

r = cutGlobalPositioningPins(r, grid_offsets, pattern_spacing, led_offset, bump_position, bump_dia, bump_tolerance)

wp = r.faces(">Z").workplane()
for row_offset in grid_offsets:
    for col_offset in grid_offsets:
        wp = cutPotmeterAndLed(
            wp, col_offset * pattern_spacing, row_offset * pattern_spacing,
            up_thickness, pot_dia, led_dia, led_offset,
            bump0_pos=bump0_pos, bump0_dia=bump0_dia, bump_tolerance=bump_tolerance,
        )
r = wp


show_object(r, name="ALU_FP_XX16-BASE")
