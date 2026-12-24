"""One-tube dart, its drone rack and its road post. Millimetres and grams inside; pages show US units.

Dart frame: +Z up the tube, z=0 is the soil stop (the ground), +Y is the side the mic listens from.
Rack frame: the X500 bottom plate is z=0, +X outboard (away from the drone's middle), pin at x=0.

MEASURE marks a bought part whose real size must be checked with calipers before printing. The tube is
the one that matters: change TUBE_OD / TUBE_ID here and everything that touches it follows.
"""
import math
from pathlib import Path
import cadquery as cq

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "gpt61" / "out"          # vendor models of the bought boards, mic and servo
PETG, PC, STEEL, FOAM = 1.27e-3, 1.20e-3, 7.85e-3, 0.030e-3   # g/mm3

# ---- bought parts ---------------------------------------------------------------------------
TUBE_OD, TUBE_ID, TUBE_L = 28.2, 26.9, 406.4   # clear T8 lamp guard, 48 in cut in three. MEASURE both diameters
NAIL_L, NAIL_D = 124.6, 5.72                   # 40d common nail, 5 in x 0.225 in, with its head snipped off
CELL_D, CELL_L, CELL_G = 18.4, 65.0, 48.0      # Samsung 25R with leads and a plug
FPC = (100.0, 10.0, 0.3)                       # the kit's LoRa antenna. MEASURE
SCREW_PILOT, SCREW_CLEAR = 2.6, 3.4            # one M3 x 8 self-tapping screw closes the dart
PIPE_ID = 15.8                                 # 1/2 in schedule 40 PVC, for the road post

# ---- dart -----------------------------------------------------------------------------------
GAP_IN, GAP_OUT = 0.35, 0.30                   # on diameter: parts inside the tube; the cap over it
FLANGE_D, FLANGE_T = 40.0, 3.0                 # soil stop
PLUG_D = TUBE_ID - GAP_IN
NAIL_TOP, FLOOR_T = 26.0, 6.0                  # the nail stops against a solid 1/4 in floor, so it can never reach the cell
CUP_Z = NAIL_TOP + FLOOR_T
CUP_TOP = 76.0
TUBE_Z0 = FLANGE_T
TUBE_Z1 = TUBE_Z0 + TUBE_L                     # 409.4
CELL_Z0 = CUP_Z + 2.0                          # 2 mm foam pad under the cell
TIP_Z = NAIL_TOP - NAIL_L                      # -98.6: 3.9 in of nail in the ground

SPINE_Y0, SPINE_T = -8.0, 2.0                  # sled backbone, flat side down on the print bed
SLED_Z0 = 241.0
STACK_Z0, STACK_H = SLED_Z0 + 1.0, 22.5        # USB socket faces down, open when the sled is out
MIC_Z = 279.0
FPC_Z0 = 296.0
SCREW_Z = TUBE_Z1 - 6.0

SKIRT_ID = TUBE_OD + GAP_OUT
SKIRT_OD = SKIRT_ID + 2.4
SKIRT_Z0, SHOULDER_Z = TUBE_Z1 - 49.0, TUBE_Z1 + 0.6
FIN_R, FIN_T = 28.0, 1.2
DOME_TOP_R, DOME_TOP_Z = 7.5, SHOULDER_Z + (SKIRT_OD / 2 - 7.5)   # 45 degree cone: prints without support
TONGUE_T, TONGUE_W, EYE_D = 6.0, 14.0, 5.8
PIN_Z = DOME_TOP_Z + 12.0
FOAM_OD, FOAM_L = 50.0, 44.0

# ---- rack -----------------------------------------------------------------------------------
RAIL_Y, RAIL_Z, RAIL_D = 30.0, -13.0, 10.0     # Holybro X500 payload rails, from the maker's STEP
RACK_X = 105.0                                 # pin line, front (+) and rear (-)
DART_Y, BAR_Z, BAR_D = 46.0, -46.0, 5.0
GAP_Y, CHEEK_T = 7.0, 3.0
STOP_X, WALL_T, OUT_X = -17.0, 3.0, 8.0
PLATE_Z1, PLATE_T = -18.5, 3.0
SHAFT_Z, HORN_R, TRAVEL = -29.0, 12.0, 11.0
HALF_Y = DART_Y + GAP_Y / 2 + CHEEK_T          # 52.5
PLATE_X1 = 11.5                                # the top plate runs past the cheeks to take the GPS mast
GPS_X, GPS_Y = (-15.5, 7.5), 11.5              # mast base: 23 mm square of M3, from the maker's STEP
SERVO_X0 = STOP_X - 17.0                       # case bottom; tabs rest on the wall's outboard face


def cyl(r, z0, z1, x=0, y=0):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(r).extrude(z1 - z0)


def cone(r0, r1, z0, z1):
    return cq.Workplane("XY").add(cq.Solid.makeCone(r0, r1, z1 - z0, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1)))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def ycyl(r, y0, y1, x=0, z=0):
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(r, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


# ---- printed: dart --------------------------------------------------------------------------
def nose():
    """Soil stop, nail holder and cell cup. Glued into the tube for good. Prints flange down."""
    s = cyl(FLANGE_D / 2, 0, FLANGE_T).faces("<Z").edges().chamfer(0.8)
    s = s.union(cyl(PLUG_D / 2, FLANGE_T, CUP_Z + 2))                          # gluing land
    s = s.union(cone(PLUG_D / 2, 11.0, CUP_Z + 2, CUP_Z + 2 + PLUG_D / 2 - 11.0))
    s = s.union(cyl(11.0, CUP_Z + 2, CUP_TOP))                                 # thin cup round the cell
    s = s.union(cone(11.0, PLUG_D / 2, CUP_TOP - 5 - (PLUG_D / 2 - 11), CUP_TOP - 5)).union(cyl(PLUG_D / 2, CUP_TOP - 5, CUP_TOP))
    # hollow the base, leaving a boss round the nail and four ribs
    hollow = cyl(PLUG_D / 2 - 1.8, FLANGE_T, NAIL_TOP - 4).cut(cyl(6.2, FLANGE_T, NAIL_TOP - 4))
    for a in range(0, 180, 90):
        hollow = hollow.cut(box(-20, 20, -1.0, 1.0, FLANGE_T, NAIL_TOP - 4).rotate((0, 0, 0), (0, 0, 1), a + 45))
    s = s.cut(hollow)
    s = s.cut(cyl(NAIL_D / 2 + 0.12, -1, NAIL_TOP))                            # nail: push fit with epoxy, stops on the floor
    s = s.cut(box(-0.5, 0.5, 0, NAIL_D / 2 + 0.8, -1, NAIL_TOP))               # lets trapped air and spare epoxy out
    s = s.cut(cyl(CELL_D / 2 + 0.3, CUP_Z, CUP_TOP + 1))
    return s.cut(box(-1.75, 1.75, 0, 11.0, CUP_Z, CUP_TOP + 1))                # lead from the cell's far end


def disc(z0, t):
    d = cyl(PLUG_D / 2, z0, z0 + t)
    return d.intersect(box(-20, 20, SPINE_Y0, 20, z0, z0 + t))


def sled():
    """Boards, mic and antenna on one strip that slides out of the tube. Prints flat on its back."""
    top = TUBE_Z1 - 0.5
    s = box(-10, 10, SPINE_Y0, SPINE_Y0 + SPINE_T, SLED_Z0, FPC_Z0 - 4)
    s = s.union(box(-7, 7, SPINE_Y0, SPINE_Y0 + SPINE_T, FPC_Z0 - 4, top))
    s = s.union(disc(266.5, 2.4)).union(disc(290, 2.4)).union(disc(top - 11.5, 11.5))
    s = s.cut(box(-5, 5, SPINE_Y0 + SPINE_T, 5.5, 200, 300).intersect(box(-20, 20, -20, 20, 264, 294)))   # wires pass
    s = s.cut(cyl(9.2, top - 8.5, top + 1).intersect(box(-20, 20, -20, 4.5, 0, 500)))                      # lighten the top block
    # two rails carry the mic board just inside the tube wall
    for x in (-7.0, 5.4):
        s = s.union(box(x, x + 1.6, SPINE_Y0, 9.0, 268.9, 290))
    s = s.union(box(-7, 7, 8.0, 9.0, 268.9, 270.6))                            # ledge under the mic board
    s = s.cut(cq.Workplane("XZ", origin=(0, 20, SCREW_Z)).circle(SCREW_PILOT / 2).extrude(16))
    for x in (-10.1, 8.5):                                                     # one zip tie holds the boards
        s = s.cut(box(x, x + 1.6, -20, 20, 251.5, 255.0))
    return s


def cap():
    """Rain cap, fins and hanging eye in one. Fits over the tube like a lid. Prints skirt down."""
    s = cyl(SKIRT_OD / 2, SKIRT_Z0, SHOULDER_Z).union(cone(SKIRT_OD / 2, DOME_TOP_R, SHOULDER_Z, DOME_TOP_Z))
    h = SHOULDER_Z - SKIRT_Z0
    r0, t = SKIRT_OD / 2 - 0.4, FIN_R
    pts = [(r0, SKIRT_Z0), (r0 + 1.2, SKIRT_Z0), (t, SKIRT_Z0 + t - r0 - 1.2), (t, SHOULDER_Z - (t - r0) * 0.9), (r0, SHOULDER_Z)]
    fin = cq.Workplane("XZ", origin=(0, FIN_T / 2, 0)).polyline(pts).close().extrude(FIN_T)
    for a in (45, 135, 225, 315):
        s = s.union(fin.rotate((0, 0, 0), (0, 0, 1), a))
    eye = box(-TONGUE_W / 2, TONGUE_W / 2, -TONGUE_T / 2, TONGUE_T / 2, DOME_TOP_Z - 3, PIN_Z)
    eye = eye.union(ycyl(TONGUE_W / 2, -TONGUE_T / 2, TONGUE_T / 2, 0, PIN_Z))
    s = s.union(eye).cut(ycyl(EYE_D / 2, -10, 10, 0, PIN_Z))
    s = s.cut(cyl(SKIRT_ID / 2, SKIRT_Z0 - 1, TUBE_Z1 + 0.1))
    s = s.cut(cone(SKIRT_ID / 2 - 0.8, 5.0, TUBE_Z1 + 0.1, TUBE_Z1 + 0.1 + SKIRT_ID / 2 - 0.8 - 5.0).intersect(cyl(20, 0, DOME_TOP_Z - 1.6)))
    return s.cut(cq.Workplane("XZ", origin=(0, 20, SCREW_Z)).circle(SCREW_CLEAR / 2).extrude(10))


# ---- printed: rack --------------------------------------------------------------------------
def hanger():
    """Holds two darts by their eyes, front or rear, zip-tied to the X500's rails. Prints wall down, no support."""
    x0 = STOP_X - WALL_T
    s = box(x0, PLATE_X1, -HALF_Y, HALF_Y, PLATE_Z1 - PLATE_T, PLATE_Z1)
    for y in (-RAIL_Y, RAIL_Y):                                                # saddles
        s = s.union(box(x0, OUT_X, y - 6, y + 6, PLATE_Z1 - 0.1, RAIL_Z - 1))
    s = s.union(box(x0, STOP_X, -HALF_Y, HALF_Y, BAR_Z + 4, PLATE_Z1))         # inboard wall
    for y in (-DART_Y, DART_Y):
        s = s.union(box(x0, STOP_X, y - GAP_Y / 2 - CHEEK_T, y + GAP_Y / 2 + CHEEK_T, BAR_Z - 25, PLATE_Z1))   # swing stop
        for side in (-1, 1):
            c = y + side * (GAP_Y + CHEEK_T) / 2
            ch = box(x0, OUT_X, c - CHEEK_T / 2, c + CHEEK_T / 2, BAR_Z - 7, PLATE_Z1)
            s = s.union(ch)
    for y in (-RAIL_Y, RAIL_Y):
        s = s.cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(RAIL_D / 2 + 0.1, 80, cq.Vector(-40, y, RAIL_Z), cq.Vector(1, 0, 0))))
        for x in (-12.0, 1.0):                                                 # zip-tie slots, both sides of each rail
            for dy in (-7.6, 7.6):
                s = s.cut(box(x, x + 4.0, y + dy - 1.0, y + dy + 1.0, -40, 0).intersect(box(-40, 40, -60, 60, PLATE_Z1 - PLATE_T - 1, 0)))
    # pin holes: pointed roof so they print clean on their side
    r = BAR_D / 2 + 0.25
    hole = ycyl(r, -60, 60, 0, BAR_Z)
    tip = cq.Workplane("XZ", origin=(0, 60, 0)).polyline([(0, BAR_Z + r), (0, BAR_Z - r), (r * 1.414, BAR_Z)]).close().extrude(120)
    s = s.cut(hole.union(tip))
    # servo window and its two screw holes
    s = s.cut(box(x0 - 1, STOP_X + 1, -17.2, 6.3, SHAFT_Z - 6.4, SHAFT_Z + 6.4))
    for y in (-19.2, 8.3):
        s = s.cut(cq.Workplane("YZ", origin=(x0 - 1, y, SHAFT_Z)).circle(0.8).extrude(WALL_T + 2))
    for x in GPS_X:                                                            # GPS mast screws (front rack only)
        for y in (-GPS_Y, GPS_Y): s = s.cut(cyl(SCREW_PILOT / 2, PLATE_Z1 - PLATE_T - 0.2, PLATE_Z1 + 1, x, y))
    return s


def shuttle(shift=0.0):
    """One bar pins both darts. Pushed one way it frees one dart; pushed the other way, the other. Prints flat."""
    half = DART_Y + GAP_Y / 2 + CHEEK_T * 0.6
    s = ycyl(BAR_D / 2, -half, half, 0, BAR_Z)
    s = s.union(box(0.3, 2.1, -6, 6, BAR_Z - 1.5, SHAFT_Z - 2.4))
    s = s.cut(box(2.1, 5, -60, 60, BAR_Z - 10, BAR_Z + 10))                    # one flat face for the bed
    slot = box(-2, 6, -1.15, 1.15, SHAFT_Z - HORN_R - 1.3, SHAFT_Z - 2.0)
    s = s.cut(slot.intersect(box(-9, 9, -9, 9, SHAFT_Z - HORN_R - 1.3, SHAFT_Z)))
    return s.translate((0, shift, 0))


# ---- printed: post and tools ----------------------------------------------------------------
def bushing():
    """Turns a dart into a road post: drops into 1/2 in PVC pipe, the dart's nail drops into it."""
    s = cyl(15.0, -4, 0).union(cyl((PIPE_ID - 0.4) / 2, -58, -4)).faces("<Z").edges().chamfer(1.0)
    return s.cut(cyl(NAIL_D / 2 + 0.25, -70, 10))


def drill_jig():
    """Slips over the tube's top end and guides the two holes: 1/8 in for the screw, 5/32 in for the mic."""
    zb = MIC_Z - 9
    s = cyl(17.0, zb, TUBE_Z1 + 3).cut(cyl(SKIRT_ID / 2, zb - 1, TUBE_Z1))
    s = s.cut(box(-30, 30, -30, -3.5, zb - 1, TUBE_Z1 - 14)).cut(cyl(9, zb, TUBE_Z1 + 9))
    for z, d in ((SCREW_Z, 3.4), (MIC_Z, 4.2)):
        s = s.union(cq.Workplane("XZ", origin=(0, 21, z)).circle(6).extrude(6).cut(cyl(SKIRT_ID / 2, 0, 500)))
        s = s.cut(cq.Workplane("XZ", origin=(0, 30, z)).circle(d / 2).extrude(28))
    return s


def fit_gauge():
    """Print this first: the plug must slide into your tube and the ring must slide over it."""
    plug = cyl(PLUG_D / 2, 0, 8).cut(cyl(PLUG_D / 2 - 2, -1, 9))
    ring = cyl(SKIRT_OD / 2, 0, 8).cut(cyl(SKIRT_ID / 2, -1, 9)).translate((34, 0, 0))
    return plug.union(ring).union(box(PLUG_D / 2 - 1, 34 - SKIRT_ID / 2 - 0.4, -3, 3, 0, 2))


PRINTED = {  # name: (maker, how many for one dart / rack / post, rotation that puts it on the bed)
    "nose": (nose, "1 a dart", None),
    "sled": (sled, "1 a dart", ((1, 0, 0), 90)),
    "cap": (cap, "1 a dart", None),
    "hanger": (hanger, "2 a drone", ((0, 1, 0), -90)),
    "shuttle": (shuttle, "2 a drone", ((0, 1, 0), 90)),
    "bushing": (bushing, "1 a post", ((1, 0, 0), 180)),
    "drill_jig": (drill_jig, "1 for the bench", ((1, 0, 0), 180)),
    "fit_gauge": (fit_gauge, "1, before anything else", None),
}


def on_bed(name, s):
    rot = PRINTED[name][2]
    if rot: s = s.rotate((0, 0, 0), rot[0], rot[1])
    b = s.val().BoundingBox()
    return s.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


# ---- bought parts, in the dart frame ---------------------------------------------------------
def _step(name): return cq.importers.importStep(str(OLD / name)).vals()


def solids(name): return [x for v in _step(name) for x in v.Solids()]


def tube():
    s = cyl(TUBE_OD / 2, TUBE_Z0, TUBE_Z1).cut(cyl(TUBE_ID / 2, TUBE_Z0 - 1, TUBE_Z1 + 1))
    for z, d in ((SCREW_Z, SCREW_CLEAR), (MIC_Z, 4.0)):
        s = s.cut(cq.Workplane("XZ", origin=(0, 20, z)).circle(d / 2).extrude(15))
    return s


def nail(): return cyl(NAIL_D / 2, TIP_Z + 8, NAIL_TOP).union(cone(0.4, NAIL_D / 2, TIP_Z, TIP_Z + 8))


def cell(i=0): return cyl(CELL_D / 2, CELL_Z0 + i * (CELL_L + 2), CELL_Z0 + i * (CELL_L + 2) + CELL_L)


def boards():
    loc = cq.Location(cq.Plane(origin=(0, SPINE_Y0 + SPINE_T + 0.4 - 2.71, STACK_Z0 + 572.48), xDir=(0, 0, -1), normal=(0, 1, 0)))
    return [s.moved(loc) for s in solids("bought_xiao_wio_stack.step")]


def mic():
    # board's outer face at y=11.0; its sound hole faces the hole in the tube
    loc = cq.Location(cq.Plane(origin=(-8.0, 11.0 - 14.02, MIC_Z - 568.7), xDir=(0, 0, 1), normal=(1, 0, 0)))
    return [s.moved(loc) for s in solids("bought_inmp441.step")]


def gasket(): return cq.Workplane("XZ", origin=(0, 13.3, MIC_Z)).circle(4.5).circle(1.6).extrude(2.3).intersect(cyl(TUBE_ID / 2, 0, 500))


def antenna(): return box(-5, 5, SPINE_Y0 + SPINE_T, SPINE_Y0 + SPINE_T + FPC[2], FPC_Z0, FPC_Z0 + FPC[0])


def foam(): return cyl(FOAM_OD / 2, MIC_Z - FOAM_L / 2, MIC_Z + FOAM_L / 2).cut(cyl(TUBE_OD / 2, 0, 500))


def screw():
    y0 = SKIRT_OD / 2
    s = cq.Workplane("XZ", origin=(0, y0, SCREW_Z)).circle(1.45).extrude(8)
    return s.union(cq.Workplane("XZ", origin=(0, y0 + 2.0, SCREW_Z)).circle(2.8).extrude(2.0))


def dart_rows(cells=1):
    """(name, shape, colour, grams). Grams from volume x density, or the maker's figure."""
    n, s, c, t, a, f = nose(), sled(), cap(), tube(), nail(), foam()
    g = lambda w, d: w.val().Volume() * d
    rows = [("nose", n, "body", g(n, PETG)), ("sled", s, "plate", g(s, PETG)), ("cap", c, "body", g(c, PETG)),
            ("tube", t, "tube", g(t, PC)), ("nail", a, "metal", g(a, STEEL)),
            ("foam ring", f, "foam", g(f, FOAM)), ("antenna", antenna(), "gold", 0.8), ("gasket", gasket(), "gasket", 0.1), ("screw", screw(), "metal", 0.6)]
    rows += [("cell %d" % (i + 1), cell(i), "cell", CELL_G) for i in range(cells)]
    b = cq.Workplane("XY").add(cq.Compound.makeCompound(boards())); m = cq.Workplane("XY").add(cq.Compound.makeCompound(mic()))
    return rows + [("radio and processor boards", b, "board", 4.0), ("mic board", m, "wire", 1.0)]


# ---- bought parts, in the rack frame ----------------------------------------------------------
def servo():
    loc = cq.Location(cq.Plane(origin=(SERVO_X0 + 22.2, 0, SHAFT_Z), xDir=(0, 1, 0), normal=(1, 0, 0)))
    out = []
    for s in solids("bought_SG90.step"):
        b = s.BoundingBox()
        if b.xmin < -30 or (b.zmin > 5.5 and b.xmax > 12): continue            # leads; the stock two-arm horn
        out.append(s.moved(loc))
    return out


def horn(angle=0.0):
    """The one-arm horn from the servo's bag, pointing down. MEASURE: its end hole must be about 12 mm from centre."""
    x0 = SERVO_X0 + 22.2 + 9.8
    s = cq.Workplane("XY").add(cq.Solid.makeCylinder(3.5, 5.4, cq.Vector(x0 - 3.8, 0, SHAFT_Z), cq.Vector(1, 0, 0)))
    s = s.union(box(x0, x0 + 1.6, -2.4, 2.4, SHAFT_Z - HORN_R - 2.2, SHAFT_Z))
    s = s.union(cq.Workplane("XY").add(cq.Solid.makeCylinder(1.0, 7.5, cq.Vector(x0 - 1.0, 0, SHAFT_Z - HORN_R), cq.Vector(1, 0, 0))))
    return s.rotate((0, 0, SHAFT_Z), (1, 0, SHAFT_Z), angle)


def rack_angle(shift): return math.degrees(math.asin(max(-1, min(1, shift / HORN_R))))


def hang(shape, side, swing=0.0, drop=0.0):
    """Move a dart-frame shape so it hangs from the pin at y = side*DART_Y, swung `swing` degrees outboard."""
    s = shape.translate((0, side * DART_Y, BAR_Z - PIN_Z - drop))
    return s.rotate((0, 0, BAR_Z), (0, 1, BAR_Z), -swing) if swing else s


def to_drone(shape, front=True):
    """Rack frame to aircraft frame. The rear rack is the same part turned round."""
    return shape.translate((RACK_X, 0, 0)) if front else shape.translate((RACK_X, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 180)
