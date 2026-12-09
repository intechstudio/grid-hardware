from types import SimpleNamespace

import cadquery as cq

# Shared plate/lightpipe parameters - single source of truth for values that
# multiple projects (the front panel and the lightpipe) both depend on, so
# they can't silently drift apart between files.
UP_THICKNESS = 1
DOWN_THICKNESS = 1
PATTERN_SPACING = 26.67

# Front panel per-channel hole dimensions.
POT_DIA = 8
LED_DIA = 2.9
LED_OFFSET = 8.5

# BU16's per-channel button cutout and grid spacing (buttons need more
# clearance between centers than the pot/LED grid's PATTERN_SPACING).
BUTTON_WIDTH = 19
BUTTON_HEIGHT = 19
BUTTON_FILLET = 1
BUTTON_SPACING = 25.876

# PBF4's per-channel fader slot.
FADER_WIDTH = 2.1
FADER_HEIGHT = 38.1

# EF44's per-channel long fader slot - same width, longer travel.
LONG_FADER_WIDTH = 2.1
LONG_FADER_HEIGHT = 68.1

# Front panel clearance holes (cutLed) and the lightpipe's own physical bumps
# must match exactly to fit together.
BUMP0_POS = 5
BUMP0_DIA = 1.5
BUMP_TOLERANCE = 0.2

# The lightpipe bridge's locating slot/bump pair, and the matching clearance
# holes cutGlobalPositioningPins cuts into the panel for it.
SLOT_INNER_DIA = 7.5
SLOT_INNER_LEN = 12.5
SLOT_OUTER_DIA = 7.5 + 1.5 * 2
SLOT_OUTER_LEN = 15


def lightpipe_bump_position(
    inner_dia=SLOT_INNER_DIA, inner_len=SLOT_INNER_LEN,
    outer_dia=SLOT_OUTER_DIA, outer_len=SLOT_OUTER_LEN,
):
    inner_offset = (inner_len - inner_dia) / 2
    outer_offset = (outer_len - outer_dia) / 2
    return (outer_offset / 2 + outer_len / 2 + inner_offset / 2 + inner_len / 2) / 2


def lightpipe_bump_dia(inner_dia=SLOT_INNER_DIA, outer_dia=SLOT_OUTER_DIA):
    return (outer_dia - inner_dia) / 2


def lip_inner_wall(lip_pos=51.37 - 1, lip_tolerance=0.25):
    """Distance from center to the lip recess's inner wall, on each of the 4
    sides. Callable before build_base_plate(), e.g. to size a cutout that
    must reach past this wall (positioning it pre-fillet via extra_cutouts
    avoids a stray sliver face from cutting against the already-filleted
    result afterward)."""
    return lip_pos - lip_tolerance


def led_window_cutouts(
    col_offsets, row_offsets, led_offset=LED_OFFSET, led_dia=LED_DIA,
    lip_pos=51.37 - 1, lip_tolerance=0.25, window_overlap=0.3,
):
    """(x, y, width, height) cutouts for the top-row LED window that bridges
    into the lip recess - one per column, at the row nearest the +Y edge.
    col_offsets/row_offsets are absolute mm positions (already multiplied by
    pattern_spacing by the caller), not unitless grid indices. Pass straight
    into build_base_plate(extra_cutouts=...) - must be computed before
    build_base_plate() runs (it needs the plate's own lip_inner_wall) and
    cut pre-fillet via extra_cutouts rather than as a later cut from a
    per-channel function like cutLed, which produced a stray sliver face
    against the already-filleted plate."""
    wall = lip_inner_wall(lip_pos, lip_tolerance)
    window_size = led_dia * 0.6
    top_row_y = max(row_offsets)
    window_y = max(
        top_row_y + led_offset + led_dia / 2,
        wall + window_overlap - window_size / 2,
    )
    return [
        (col, window_y, window_size, window_size)
        for col in col_offsets
    ]


def build_base_plate(
    up_thickness=UP_THICKNESS,
    down_thickness=DOWN_THICKNESS,
    corner_fillet=0.35,
    pattern_spacing=PATTERN_SPACING,
    plate_size=104.3,
    bolt_dia=1.6 + 0.2,
    bolt_spacing=100,
    mag_x=47 * 2,
    mag_y=51.7 * 2,
    stud_base_width=3,
    stud_top_width=1.8,
    stud_height=1.05,
    spacer_dia=7 + 0.5,
    lip_pos=51.37 - 1,  # Must subtract the thickness of the INTERFACE board
    mag_dia=5.5,
    mag_fillet=0.72,  # measured from model
    lip_tolerance=0.25,
    extra_cutouts=(),  # iterable of (x, y, width, height) rects, cut full-depth
                        # before the shared fillet below - a feature that must
                        # reach into the lip recess (e.g. a window bridging
                        # into it) belongs here, not as a later separate cut
                        # against the already-filleted plate.
):
    # Define the 2D profile points for the magnet covering stud relative to the magnet position
    points = [
        (stud_base_width / 2, 0),
        (stud_top_width / 2, stud_height),
        (-stud_top_width / 2, stud_height),
        (-stud_base_width / 2, 0),
    ]

    # Build the solid
    stud = (
        cq.Workplane("XY")
        .center(mag_x / 2, mag_y / 2)
        .polyline(points)
        .close()
        .extrude(up_thickness)
    )

    # Union it with the mirror of itself
    stud = stud.union(stud.mirror("YZ"))

    # Apply a polar pattern
    for angle in (90, 180, 270):
        stud = stud.union(stud.rotate((0, 0, 0), (0, 0, 1), angle))

    # base plate
    r = cq.Workplane("XY").rect(plate_size, plate_size).extrude(up_thickness)\
        .faces("<Z").extrude(-down_thickness).workplane().rarray(bolt_spacing, bolt_spacing, 2, 2).hole(bolt_dia)\
        .edges("|Z").fillet(corner_fillet)

    r = r.faces(">Z").workplane(offset=-up_thickness)\
        .rarray(pattern_spacing * 2, pattern_spacing * 2, 2, 2).circle(spacer_dia / 2).cutBlind(-10)\
        .rarray(mag_x, mag_y, 2, 2).circle(mag_dia / 2 + lip_tolerance).cutBlind(-10)\
        .rarray(mag_y, mag_x, 2, 2).circle(mag_dia / 2 + lip_tolerance).cutBlind(-10)\
        .rarray(102, 102, 2, 2).circle(3.5).cutBlind(-10)\
        .polarArray(lip_pos + 2 - lip_tolerance, 0, 360, 4).rect(4, 95).cutBlind(-10)\
        .edges("|Z").fillet(mag_fillet - lip_tolerance / 2)

    for cx, cy, cw, ch in extra_cutouts:
        # Anchored at z=0 (the internal step, same as the cuts above) - this
        # only removes material in the down_thickness layer, matching the
        # original blind pocket (not a full-depth cut through up_thickness).
        cutout = cq.Workplane("XY").center(cx, cy).rect(cw, ch).extrude(-10)
        r = r.newObject([r.findSolid().cut(cutout.val())])

    r = r.union(stud)

    return SimpleNamespace(
        r=r,
        up_thickness=up_thickness,
        down_thickness=down_thickness,
        pattern_spacing=pattern_spacing,
        mag_x=mag_x,
        mag_y=mag_y,
        plate_size=plate_size,
        lip_inner_wall=lip_inner_wall(lip_pos, lip_tolerance),
    )


# NOTE: wp must stay on the original top-face plane throughout - re-deriving
# it via .faces(">Z") after a cut is unreliable once the top face is no longer
# symmetric (face selection silently jumps to the wrong coplanar face).
# Each cut tool is anchored at the real top surface (z=up_thickness), not z=0
# (the internal step) - cq.Workplane("XY") alone sits at z=0, so extruding -10
# from there misses the up_thickness layer entirely and leaves the hole
# half-plugged.

def cutPotmeter(wp, x, y, up_thickness, pot_dia=POT_DIA, pin_dia=2.5, pin_dy=6):
    tool = cq.Workplane("XY").workplane(offset=up_thickness).center(x, y).circle(pot_dia / 2).extrude(-10)
    solid = wp.findSolid().cut(tool.val())
    wp = wp.newObject([solid])

    # Blind hole for the potmeter's positioning pin, pin_dy below center.
    # Anchored at z=0 (the internal step), not up_thickness - it only needs
    # to reach down through down_thickness, same reference as the lip
    # recess/magnet holes/window. Cut separately from the pot hole above,
    # not fused into one tool - different Z anchors/extents fused together
    # is what produced a corner-dependent sliver face in an earlier version.
    pin_tool = cq.Workplane("XY").center(x, y - pin_dy).circle(pin_dia / 2).extrude(-10)
    solid = wp.findSolid().cut(pin_tool.val())
    return wp.newObject([solid])


def cutLed(wp, x, y, up_thickness, led_dia=LED_DIA, bump0_pos=BUMP0_POS, bump0_dia=BUMP0_DIA, bump_tolerance=BUMP_TOLERANCE):
    tool = cq.Workplane("XY").workplane(offset=up_thickness).center(x, y).circle(led_dia / 2).extrude(-10)
    solid = wp.findSolid().cut(tool.val())
    wp = wp.newObject([solid])

    # Bump-clearance holes flanking the LED, +-bump0_pos in X at the LED's own
    # Y. Blind (anchored z=0, not up_thickness) and cut separately from the
    # LED hole above - fusing features with different Z anchors into one tool
    # is what produced a corner-dependent sliver face in an earlier version.
    bump_tool = (
        cq.Workplane("XY").center(x - bump0_pos, y).circle(bump0_dia / 2 + bump_tolerance).extrude(-20)
        .union(cq.Workplane("XY").center(x + bump0_pos, y).circle(bump0_dia / 2 + bump_tolerance).extrude(-20))
    )
    solid = wp.findSolid().cut(bump_tool.val())
    return wp.newObject([solid])


def cutPotmeterAndLed(
    wp, x, y, up_thickness, pot_dia=POT_DIA, led_dia=LED_DIA, led_offset=LED_OFFSET,
    pin_dia=2.5, pin_dy=6, bump0_pos=BUMP0_POS, bump0_dia=BUMP0_DIA, bump_tolerance=BUMP_TOLERANCE,
):
    wp = cutPotmeter(wp, x, y, up_thickness, pot_dia, pin_dia, pin_dy)
    wp = cutLed(wp, x, y + led_offset, up_thickness, led_dia, bump0_pos, bump0_dia, bump_tolerance)
    return wp


def cutButton(wp, x, y, up_thickness, button_width=BUTTON_WIDTH, button_height=BUTTON_HEIGHT, button_fillet=BUTTON_FILLET):
    tool = (
        cq.Workplane("XY").workplane(offset=up_thickness).center(x, y)
        .rect(button_width, button_height).extrude(-10)
        .edges("|Z").fillet(button_fillet)
    )
    solid = wp.findSolid().cut(tool.val())
    return wp.newObject([solid])


def cutFader(wp, x, y, up_thickness, fader_width=FADER_WIDTH, fader_height=FADER_HEIGHT):
    # Fully rounded slot (stadium shape), oriented along whichever
    # dimension is longer: a rectangle shortened by one radius on each end
    # along that axis, capped with two circles of that radius - not a
    # rect+fillet, since a fillet radius equal to half the short dimension
    # is degenerate (the straight edge it would round vanishes) and OCC
    # refuses the operation outright.
    radius = min(fader_width, fader_height) / 2
    if fader_width >= fader_height:
        body_width, body_height = fader_width - fader_height, fader_height
        end_dx, end_dy = body_width / 2, 0
    else:
        body_width, body_height = fader_width, fader_height - fader_width
        end_dx, end_dy = 0, body_height / 2
    tool = cq.Workplane("XY").workplane(offset=up_thickness).center(x, y).rect(body_width, body_height).extrude(-10)
    for end_sign in (-1, 1):
        cap = (
            cq.Workplane("XY").workplane(offset=up_thickness)
            .center(x + end_sign * end_dx, y + end_sign * end_dy)
            .circle(radius).extrude(-10)
        )
        tool = tool.union(cap)
    solid = wp.findSolid().cut(tool.val())
    return wp.newObject([solid])


def cutGlobalPositioningPins(r, row_offsets, pattern_spacing, bump_position, bump_dia, led_offset=LED_OFFSET, bump_tolerance=BUMP_TOLERANCE):
    # Lightpipe-bridge positioning-pin clearance: not tied to the per-channel
    # grid (x = +-pattern_spacing matches the bridge's own spacing, not any
    # of the 4 channel columns), so this is a standalone, one-shot cut rather
    # than a per-point function like cutPotmeter/cutLed. Built on independent
    # cq.Workplane("XY") tools + one .cut(), not .faces(">Z") re-derived
    # mid-chain, for the same reason cutPotmeter/cutLed are.
    # row_offsets are absolute mm positions (already multiplied by
    # pattern_spacing by the caller); pattern_spacing itself is still needed
    # separately for the bridge's own X spacing (col_sign), unrelated to the
    # row grid.
    bump_row_y = led_offset - bump_position + 1.5 / 2
    tool = None
    for col_sign in (-1, 1):
        for row_offset in row_offsets:
            circle = (
                cq.Workplane("XY")
                .center(col_sign * pattern_spacing, bump_row_y + row_offset)
                .circle(bump_dia / 2 + bump_tolerance)
                .extrude(-20)
            )
            tool = circle if tool is None else tool.union(circle)
    return r.newObject([r.findSolid().cut(tool.val())])
