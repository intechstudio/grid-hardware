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
    cutFader,
    cutLed,
    cutLipRecess,
    cutPotmeterAndLed,
    led_window_cutouts,
)

pattern_spacing = PATTERN_SPACING

# Pot/fader columns use the pot/LED grid spacing; the button row uses
# BU16's own (wider) button spacing instead.
pbf4_x_offsets = tuple(x * pattern_spacing for x in (-1.5, -0.5, 0.5, 1.5))
pbf4_button_x_offsets = tuple(x * BUTTON_SPACING for x in (-1.5, -0.5, 0.5, 1.5))

POT_ROW_Y = 40.005
FADER_ROW_Y = 0
FADER_LED_Y = 25
BUTTON_ROW_Y = -38.814

# LED window bridging into the lip recess, one per pot column - must be
# cut pre-fillet via extra_cutouts (see led_window_cutouts' own docstring
# for why).
window_cutouts = led_window_cutouts(pbf4_x_offsets, [POT_ROW_Y])

base = build_base_plate(pattern_spacing=pattern_spacing, extra_cutouts=window_cutouts)
r = base.r
up_thickness = base.up_thickness

r = cutLipRecess(r, base.mag_x, base.mag_y)

wp = r.faces(">Z").workplane()
for x in pbf4_x_offsets:
    wp = cutPotmeterAndLed(wp, x, POT_ROW_Y, up_thickness)
    wp = cutFader(wp, x, FADER_ROW_Y, up_thickness)
    wp = cutLed(wp, x, FADER_LED_Y, up_thickness)
for x in pbf4_button_x_offsets:
    wp = cutButton(wp, x, BUTTON_ROW_Y, up_thickness)
r = wp


show_object(r, name="ALU_FP_PBF4-BASE")
