import os
import sys

import cadquery as cq

_design_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _design_dir not in sys.path:
    sys.path.insert(0, _design_dir)

from ALU_FP_BASE.ALU_FP_BASE import build_base_plate, lip_inner_wall as compute_lip_inner_wall

pattern_spacing = 26.67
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
bump0_dia = 1.5
bump0_pos = 5


slot_inner_dia = 7.5
slot_inner_len = 12.5
slot_inner_offset = (slot_inner_len-slot_inner_dia)/2
slot_outter_dia = 7.5+1.5*2
slot_outter_len = 15
slot_outter_offset = (slot_outter_len-slot_outter_dia)/2
bump_position =  (slot_outter_offset/2 + slot_outter_len/2 + slot_inner_offset/2 + slot_inner_len/2)/2
bump_dia = (slot_outter_dia- slot_inner_dia)/2

bump_tolerance = 0.2

def cutGlobalPositioningPins(r):
    # Lightpipe-bridge positioning-pin clearance: not tied to the per-channel
    # grid (x = +-pattern_spacing matches the bridge's own spacing, not any
    # of the 4 channel columns), so this is a standalone, one-shot cut rather
    # than a per-point function like cutPositioningPin. Built on independent
    # cq.Workplane("XY") tools + one .cut(), not .faces(">Z") re-derived
    # mid-chain, for the same reason cutPotmeter/cutLed/cutPositioningPin are.
    bump_row_y = led_offset - bump_position + 1.5/2
    tool = None
    for col_sign in (-1, 1):
        for row_offset in grid_offsets:
            circle = (
                cq.Workplane("XY")
                .center(col_sign*pattern_spacing, bump_row_y + row_offset*pattern_spacing)
                .circle(bump_dia/2 + bump_tolerance)
                .extrude(-20)
            )
            tool = circle if tool is None else tool.union(circle)
    return r.newObject([r.findSolid().cut(tool.val())])


# NOTE: wp must stay on the original top-face plane throughout - re-deriving
# it via .faces(">Z") after a cut is unreliable once the top face is no longer
# symmetric (face selection silently jumps to the wrong coplanar face).
# Each cut tool is anchored at the real top surface (z=up_thickness), not z=0
# (the internal step) - cq.Workplane("XY") alone sits at z=0, so extruding -10
# from there misses the up_thickness layer entirely and leaves the hole
# half-plugged.

pin_dia = 2.5
pin_dy = 6

def cutPotmeter(wp, x, y):
    tool = cq.Workplane("XY").workplane(offset=up_thickness).center(x, y).circle(pot_dia/2).extrude(-10)
    solid = wp.findSolid().cut(tool.val())
    wp = wp.newObject([solid])

    # Blind hole for the potmeter's positioning pin, 6mm below center.
    # Anchored at z=0 (the internal step), not up_thickness - it only needs
    # to reach down through down_thickness, same reference as the lip
    # recess/magnet holes/window. Cut separately from the pot hole above,
    # not fused into one tool - different Z anchors/extents fused together
    # is what produced the corner-dependent sliver face fixed earlier.
    pin_tool = cq.Workplane("XY").center(x, y - pin_dy).circle(pin_dia/2).extrude(-10)
    solid = wp.findSolid().cut(pin_tool.val())
    return wp.newObject([solid])

def cutLed(wp, x, y):
    tool = cq.Workplane("XY").workplane(offset=up_thickness).center(x, y).circle(led_dia/2).extrude(-10)
    solid = wp.findSolid().cut(tool.val())
    wp = wp.newObject([solid])

    # Bump-clearance holes flanking the LED, +-bump0_pos in X at the LED's own
    # Y. Blind (anchored z=0, not up_thickness) and cut separately from the
    # LED hole above - fusing features with different Z anchors into one tool
    # is what produced the corner-dependent sliver face fixed earlier.
    bump_tool = (
        cq.Workplane("XY").center(x - bump0_pos, y).circle(bump0_dia/2 + bump_tolerance).extrude(-20)
        .union(cq.Workplane("XY").center(x + bump0_pos, y).circle(bump0_dia/2 + bump_tolerance).extrude(-20))
    )
    solid = wp.findSolid().cut(bump_tool.val())
    return wp.newObject([solid])

def cutPotmeterAndLed(wp, x, y):
    wp = cutPotmeter(wp, x, y)
    wp = cutLed(wp, x, y + led_offset)
    return wp


r = cutGlobalPositioningPins(r)

wp = r.faces(">Z").workplane()
for row_offset in grid_offsets:
    for col_offset in grid_offsets:
        wp = cutPotmeterAndLed(wp, col_offset * pattern_spacing, row_offset * pattern_spacing)
r = wp


show_object(r, name="ALU_FP_XX16-BASE")
# ====================== LIGHTPIPE =========================== #

# 0.2 is the support breakaway tolerance
support_tolerance=(0.2)
led_distance = 7.35 - support_tolerance
board_distance = 8.5 - support_tolerance
led_y = 47.625
ledpipe_y = 40.005+8.5
led_diameter = 2.85


#.faces(">Z").workplane(offset=-up_thickness-down_thickness)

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
    .faces(">Z").workplane().center(0,-29.46+26.67).center(0,slot_outter_offset).rarray(26.67*2,0,2,1).slot2D(slot_outter_len,slot_outter_dia, angle=90).center(0,-slot_outter_offset).extrude(-2)\
    .faces(">Z").workplane().center(0,slot_inner_offset).rarray(26.67*2,0,2,1).slot2D(slot_inner_len,slot_inner_dia, angle=90).center(0,-slot_inner_offset).cutBlind(-2)\
    .faces(">Z").workplane().center(0, +29.46-26.67 + 15).rarray(26.67*2,0,2,1).rect(50,30-1.5).cutBlind(-2)\
    .faces(">Y").workplane().rarray(26.67,0,2,1).rect(10,10).cutBlind(-10)
    
)
    
led_bridge = led_bridge.faces(">Z").workplane().center(0,-bump_position).rarray(26.67*2,0,2,1).circle(bump_dia/2).extrude(down_thickness)
# start with your single piece

# make an array of 4 parts, 26.67 mm apart in X
parts = [led_body.translate((i * 26.67-40.005, 0, 0)) for i in range(4)]

# fuse them all together
result = parts[0]
for p in parts[1:]:
    result = result.union(p)

result = result.union(led_bridge)
results = [result.translate((0, i * 7, 0)) for i in range(4)]
unioned = results[0]
for re in results[1:]:
    unioned = unioned.union(re)
