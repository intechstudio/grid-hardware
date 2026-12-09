import os
import sys

import cadquery as cq

_design_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _design_dir not in sys.path:
    sys.path.insert(0, _design_dir)

from ALU_FP_BASE.ALU_FP_BASE import (
    BUMP0_DIA,
    BUMP0_POS,
    DOWN_THICKNESS,
    PATTERN_SPACING,
    SLOT_INNER_DIA,
    SLOT_INNER_LEN,
    SLOT_OUTER_DIA,
    SLOT_OUTER_LEN,
    UP_THICKNESS,
    lightpipe_bump_dia,
    lightpipe_bump_position,
)

# Shared with the front panel (ALU_FP_XX16) - sourced from ALU_FP_BASE so the
# two parts can't drift out of alignment with each other.
up_thickness = UP_THICKNESS
down_thickness = DOWN_THICKNESS
pattern_spacing = PATTERN_SPACING
bump0_dia = BUMP0_DIA
bump0_pos = BUMP0_POS

slot_inner_dia = SLOT_INNER_DIA
slot_inner_len = SLOT_INNER_LEN
slot_inner_offset = (slot_inner_len - slot_inner_dia) / 2
slot_outter_dia = SLOT_OUTER_DIA
slot_outter_len = SLOT_OUTER_LEN
slot_outter_offset = (slot_outter_len - slot_outter_dia) / 2
bump_position = lightpipe_bump_position()
bump_dia = lightpipe_bump_dia()

# ====================== LIGHTPIPE =========================== #

# 0.2 is the support breakaway tolerance
support_tolerance = 0.2
led_distance = 7.35 - support_tolerance
board_distance = 8.5 - support_tolerance
led_y = 47.625
ledpipe_y = 1.5*pattern_spacing + 8.5
led_diameter = 2.85

# LED Y POSITION ON FADER MODULE FP(PCB): PBF4: 25 (25.4k)  EF44: 29.5 (29.46)

led_body = (
    cq.Workplane("XY").workplane(offset=up_thickness).center(0, ledpipe_y)
    .circle(led_diameter/2).extrude(-up_thickness-down_thickness)\
    .faces(">Z").workplane(offset=-up_thickness-down_thickness).circle(3/2)\
    .workplane(offset=down_thickness-led_distance).center(0,led_y-ledpipe_y).rect(2.0,2.0).center(0,-led_y+ledpipe_y)\
    .loft()\
    .faces(">Z").workplane(offset=-up_thickness-down_thickness).rect(11.5,1.5).extrude(+down_thickness-led_distance+2.5)\
    .faces(">Z").workplane(offset=-up_thickness-down_thickness).center(5,led_y-ledpipe_y).rect(1.5,2).center(-10,0).rect(1.5,2).center(5,-led_y+ledpipe_y).extrude(+down_thickness-board_distance)\
    .faces(">Z").workplane(offset=-up_thickness-down_thickness).center(bump0_pos,0).circle(bump0_dia/2).center(-2*bump0_pos,0).circle(bump0_dia/2).center(5,0).extrude(down_thickness)\
    .faces("<Y").workplane().center(-2,-down_thickness-1+support_tolerance/2).rect(1,2.5)\
    .center(4,0).rect(1,2.5).cutBlind(-10)
)


pressfit_dia = 3
pressfit_width = 0.25
pressfit_chamfer = pressfit_width / 2.5
led_fitting = cq.Workplane("XY").workplane(offset=up_thickness).center(0, ledpipe_y).workplane().rect(pressfit_dia,pressfit_width).extrude(-up_thickness-down_thickness)
led_fitting = led_fitting.faces(">Z").workplane().rect(pressfit_width,pressfit_dia).extrude(-up_thickness-down_thickness)
led_fitting = led_fitting.faces(">Z").edges().chamfer(pressfit_chamfer)

led_body = led_body.union(led_fitting)


led_bridge = (
    cq.Workplane("XY").workplane(offset=-down_thickness).center(0, ledpipe_y).rect(70,1.5).extrude(-2)\
    .faces(">Z").workplane().center(0,-29.46+pattern_spacing).center(0,slot_outter_offset).rarray(pattern_spacing*2,0,2,1).slot2D(slot_outter_len,slot_outter_dia, angle=90).center(0,-slot_outter_offset).extrude(-2)\
    .faces(">Z").workplane().center(0,slot_inner_offset).rarray(pattern_spacing*2,0,2,1).slot2D(slot_inner_len,slot_inner_dia, angle=90).center(0,-slot_inner_offset).cutBlind(-2)\
    .faces(">Z").workplane().center(0, +29.46-pattern_spacing + 15).rarray(pattern_spacing*2,0,2,1).rect(50,30-1.5).cutBlind(-2)\
    .faces(">Y").workplane().rarray(pattern_spacing,0,2,1).rect(10,10).cutBlind(-10)
)

led_bridge = led_bridge.faces(">Z").workplane().center(0,-bump_position).rarray(pattern_spacing*2,0,2,1).circle(bump_dia/2).extrude(down_thickness)
# start with your single piece

# make an array of 4 parts, pattern_spacing mm apart in X
parts = [led_body.translate((i * pattern_spacing - 1.5*pattern_spacing, 0, 0)) for i in range(4)]

# fuse them all together
result = parts[0]
for p in parts[1:]:
    result = result.union(p)

result = result.union(led_bridge)
results = [result.translate((0, i * 7, 0)) for i in range(4)]
unioned = results[0]
for re in results[1:]:
    unioned = unioned.union(re)

show_object(unioned, name="PLASTIC_LIGHTPIPE_COMBINED")
