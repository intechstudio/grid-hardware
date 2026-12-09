from types import SimpleNamespace

import cadquery as cq


def lip_inner_wall(lip_pos=51.37 - 1, lip_tolerance=0.25):
    """Distance from center to the lip recess's inner wall, on each of the 4
    sides. Callable before build_base_plate(), e.g. to size a cutout that
    must reach past this wall (positioning it pre-fillet via extra_cutouts
    avoids a stray sliver face from cutting against the already-filleted
    result afterward)."""
    return lip_pos - lip_tolerance


def build_base_plate(
    up_thickness=1,
    down_thickness=1,
    corner_fillet=0.35,
    pattern_spacing=26.67,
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
