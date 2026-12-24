"""One printed body, two jobs: dropped dart and solar road post. Plus the drone rack.
Millimetres and grams inside; pages show US units.

Dart frame: +Z up the body, z=0 is the soil stop (the ground), +Y is the side the mic listens from.
Rack frame: the X500 bottom plate is z=0, +X outboard (away from the drone's middle), pin at x=0.

MEASURE marks a bought part whose real size must be checked with calipers before printing.
"""
import math
from pathlib import Path
import cadquery as cq

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "gpt61" / "out"          # vendor models of the radio board and servo
PETG, STEEL, SILICON = 1.27e-3, 7.85e-3, 2.0e-3   # g/mm3

# ---- bought parts ---------------------------------------------------------------------------
NAIL_L, NAIL_D = 124.6, 5.72                   # 40d common nail, 5 in x 0.225 in, with its head snipped off
CELL_D, CELL_L, CELL_G = 18.4, 65.0, 50.0      # 3,500 mAh 18650 with leads and a plug
FPC = (100.0, 10.0, 0.3)                       # the radio kit's LoRa antenna. MEASURE
PANEL = (70.0, 70.0, 3.0)                      # 5 V 100 mA epoxy panel. MEASURE
SCREW_PILOT, SCREW_CLEAR = 2.6, 3.4            # one M3 x 8 self-tapping screw closes the body
PIPE_ID = 15.8                                 # 1/2 in schedule 40 PVC, if the post needs height

# ---- body: one print, 9.8 in tall -------------------------------------------------------------
BODY_OD, WALL = 28.2, 1.2                      # three lines of a 0.4 mm nozzle
BODY_ID, BODY_H = BODY_OD - 2 * WALL, 250.0    # the bed allows 260
FOOT_OD, TAPER_Z = 31.0, 140.0                 # the wall thickens to 2.6 mm at the foot, where a crooked landing bends it
FLANGE_D, FLANGE_T = 42.0, 3.0                 # soil stop
NAIL_TOP, FLOOR_T = 26.0, 6.0                  # the nail stops against a solid 1/4 in floor, so it can never reach the cell
CUP_Z = NAIL_TOP + FLOOR_T
CELL_Z0 = CUP_Z + 2.0                          # 2 mm foam pad under the first cell
BAY_TOP = CELL_Z0 + 2 * CELL_L + 4.0           # room for two cells
TIP_Z = NAIL_TOP - NAIL_L                      # -98.6: 3.9 in of nail in the ground
KEY_R = 17.5                                   # one more of the same screw here keeps a post from turning

# ---- sled -------------------------------------------------------------------------------------
GAP = 0.35                                     # on diameter, sled in the body
SPINE_Y0, SPINE_T = -8.0, 2.0                  # sled backbone, flat side down on the print bed
SLED_Z0 = BAY_TOP + 2.0                        # 170
PCB_Z = SLED_Z0 + 15.0                         # middle of the boards; USB socket faces down, open when the sled is out
PCB_Y = 8.4                                    # front face of the processor board
MIC_X, MIC_Z = 4.58, PCB_Z + 8.94              # the board's own microphone, from the maker's files
FPC_Z0 = 209.0
SCREW_Z = BODY_H - 6.0

# ---- caps -------------------------------------------------------------------------------------
SKIRT_ID = BODY_OD + 0.30
SKIRT_OD = SKIRT_ID + 2.4
SKIRT_Z0, SHOULDER_Z = BODY_H - 25.0, FPC_Z0 + FPC[0] + 3.0
FIN_R, FIN_T, FIN_L = 28.0, 1.2, 49.6
DOME_TOP_R, DOME_TOP_Z = 7.5, SHOULDER_Z + (BODY_OD / 2 - 7.5)   # 45 degree cone: prints without support
TONGUE_T, TONGUE_W, EYE_D = 6.0, 14.0, 5.8
PIN_Z = DOME_TOP_Z + 12.0
SCREEN_OD, SCREEN_L, SCREEN_FILL = 44.0, 30.0, 0.12   # printed open: no walls, no top or bottom, 12% gyroid
TILT = 60.0                                    # panel, degrees from flat: sheds snow, faces the low winter sun
TRAY, LIP, TRAY_T = PANEL[0] + 5.0, 2.0, 1.6
ROOF_Z = FPC_Z0 + FPC[0] + 30.0                # where the panel's back crosses the body's axis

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


# ---- printed: body, sled, caps ----------------------------------------------------------------
def body():
    """Soil stop, nail holder, two-cell bay and mic port in one. Prints standing up, no support."""
    r = BODY_ID / 2
    s = cyl(FLANGE_D / 2, 0, FLANGE_T).faces("<Z").edges().chamfer(0.8)
    s = s.union(cone(FOOT_OD / 2 + 3.0, FOOT_OD / 2, FLANGE_T, FLANGE_T + 5.0)).union(cone(FOOT_OD / 2, BODY_OD / 2, FLANGE_T, TAPER_Z)).union(cyl(BODY_OD / 2, FLANGE_T, BODY_H))
    s = s.cut(cyl(r, CUP_Z, BODY_H + 1))
    hollow = cyl(r - 0.6, FLANGE_T, NAIL_TOP - 4).cut(cyl(6.2, FLANGE_T, NAIL_TOP - 4))                                     # lighten the base: a boss and four webs
    hollow = hollow.intersect(cone(r - 0.6, 6.2, NAIL_TOP - 4 - (r - 0.6 - 6.2), NAIL_TOP - 4).union(cyl(r - 0.6, FLANGE_T, NAIL_TOP - 4 - (r - 0.6 - 6.2))))
    for a in (45, 135): hollow = hollow.cut(box(-20, 20, -1.0, 1.0, FLANGE_T, NAIL_TOP).rotate((0, 0, 0), (0, 0, 1), a))
    s = s.cut(hollow)
    for a in (30, 150, 270):                                                   # three ribs centre the cells
        s = s.union(box(CELL_D / 2 + 0.3, r + 0.4, -0.7, 0.7, CUP_Z - 0.5, BAY_TOP).rotate((0, 0, 0), (0, 0, 1), a))
    s = s.cut(cyl(NAIL_D / 2 + 0.12, -1, NAIL_TOP))                            # nail: push fit with epoxy, stops on the floor
    s = s.cut(box(-0.5, 0.5, 0, NAIL_D / 2 + 0.8, -1, NAIL_TOP))               # lets trapped air and spare epoxy out
    s = s.cut(cyl(SCREW_CLEAR / 2, -1, FLANGE_T + 0.2, 0, -KEY_R)).cut(cyl(3.1, FLANGE_T - 0.01, FLANGE_T + 8, 0, -KEY_R))  # key screw and room for its head
    s = s.cut(cq.Workplane("XZ", origin=(0, 20, SCREW_Z)).circle(SCREW_CLEAR / 2).extrude(15))
    return s.cut(cq.Workplane("XZ", origin=(MIC_X, 20, MIC_Z)).circle(2.0).extrude(15))


def disc(z0, t):
    return cyl((BODY_ID - GAP) / 2, z0, z0 + t).intersect(box(-20, 20, SPINE_Y0, 20, z0, z0 + t))


def sled(cells=1):
    """Boards and antenna on one strip that slides out of the body. Prints flat on its back.
    With one cell a leg holds it down; snap the leg off to fit a second."""
    s = box(-9, 9, SPINE_Y0, SPINE_Y0 + SPINE_T, SLED_Z0, FPC_Z0 - 4)
    s = s.union(box(-6.5, 6.5, SPINE_Y0, SPINE_Y0 + SPINE_T, FPC_Z0 - 4, FPC_Z0 + FPC[0] - 1))
    if cells == 1: s = s.union(box(-4, 4, SPINE_Y0, SPINE_Y0 + SPINE_T, CELL_Z0 + CELL_L + 0.5, SLED_Z0 + 0.1))
    back = PCB_Y - 1.25 - 3.6 - 1.6 - 2.3                                      # rear of the radio board's metal can
    for x in (-7.0, 5.4):                                                      # two rails hold the boards off the spine, so wires run behind
        s = s.union(box(x, x + 1.6, SPINE_Y0, back, SLED_Z0, SLED_Z0 + 26.5))
    s = s.union(disc(SLED_Z0 + 27.8, 2.4)).union(disc(BODY_H - 12.0, 11.5))    # locate the sled in the bore
    s = s.cut(box(-6, 6, SPINE_Y0 + SPINE_T, 9.5, SLED_Z0 + 26, SLED_Z0 + 31))                             # wires pass
    s = s.cut(cyl(9.0, BODY_H - 13, BODY_H).intersect(box(-20, 20, SPINE_Y0 + SPINE_T, 4.0, 0, 500)))      # wires pass; leaves a block for the screw
    s = s.cut(cq.Workplane("XZ", origin=(0, 20, SCREW_Z)).circle(SCREW_PILOT / 2).extrude(17))
    for x in (-9.1, 7.5): s = s.cut(box(x, x + 1.6, -20, 20, PCB_Z - 1.7, PCB_Z + 1.8))                    # one zip tie holds the boards
    return s


def hood(top):
    """The part both caps share: a skirt over the body, a ledge that rests on its rim, and a tube round the antenna."""
    s = cyl(SKIRT_OD / 2, SKIRT_Z0, BODY_H + 2.0).union(cone(SKIRT_OD / 2, BODY_OD / 2, BODY_H + 2.0, BODY_H + 2.0 + (SKIRT_OD - BODY_OD) / 2)).union(cyl(BODY_OD / 2, BODY_H, top))
    s = s.cut(cyl(SKIRT_ID / 2, SKIRT_Z0 - 1, BODY_H + 0.1)).cut(cone(SKIRT_ID / 2, BODY_ID / 2, BODY_H + 0.1, BODY_H + 0.1 + (SKIRT_ID - BODY_ID) / 2)).cut(cyl(BODY_ID / 2, BODY_H, top + 0.01))
    return s.cut(cq.Workplane("XZ", origin=(0, 20, SCREW_Z)).circle(SCREW_CLEAR / 2).extrude(10))


def fin_cap():
    """For a dropped dart: rain cap, fins and hanging eye. Prints skirt down."""
    s = hood(SHOULDER_Z)
    top = cone(BODY_OD / 2, DOME_TOP_R, SHOULDER_Z, DOME_TOP_Z)
    eye = box(-TONGUE_W / 2, TONGUE_W / 2, -TONGUE_T / 2, TONGUE_T / 2, DOME_TOP_Z - 3, PIN_Z).union(ycyl(TONGUE_W / 2, -TONGUE_T / 2, TONGUE_T / 2, 0, PIN_Z))
    s = s.union(top.union(eye).cut(cone(BODY_ID / 2, 5.0, SHOULDER_Z, SHOULDER_Z + BODY_ID / 2 - 5.0).intersect(cyl(20, 0, DOME_TOP_Z - 1.6))))
    r0, t, z0 = BODY_OD / 2 - 0.4, FIN_R, SHOULDER_Z - FIN_L
    pts = [(r0, z0), (r0 + 1.2, z0), (t, z0 + t - r0 - 1.2), (t, SHOULDER_Z - (t - r0) * 0.9), (r0, SHOULDER_Z)]
    fin = cq.Workplane("XZ", origin=(0, FIN_T / 2, 0)).polyline(pts).close().extrude(FIN_T)
    for a in (45, 135, 225, 315): s = s.union(fin.rotate((0, 0, 0), (0, 0, 1), a))
    return s.cut(ycyl(EYE_D / 2, -10, 10, 0, PIN_Z))


def roof(shape):
    """Tray frame (panel lies in XY, looking up) to dart frame: a diamond tilted TILT degrees, facing -Y."""
    return shape.rotate((0, 0, 0), (0, 0, 1), 45).rotate((0, 0, 0), (1, 0, 0), TILT).translate((0, 0, ROOF_Z))


def sun_cap():
    """For a road post: the same hood under a tilted tray for the solar panel. Prints skirt down, corner first, no support."""
    h = TRAY / 2; big = ROOF_Z + 60
    under = roof(box(-200, 200, -200, 200, -400, 0))
    s = hood(big).intersect(under)
    keel = cq.Workplane("YZ", origin=(-1.2, 0, 0)).polyline([(-BODY_OD / 2 + 0.6, ROOF_Z - 100), (-BODY_OD / 2 + 0.6, ROOF_Z + 40), (-60, ROOF_Z + 40), (-60, ROOF_Z - 100 + 60 - BODY_OD / 2 + 0.6)]).close().extrude(2.4)
    span = roof(box(-h, h, -h, h, -400, 0))
    s = s.union(keel.intersect(under).intersect(span))                         # carries the low corner
    tray = box(-h, h, -h, h, 0, TRAY_T + PANEL[2]).cut(box(-h + LIP, h - LIP, -h + LIP, h - LIP, TRAY_T, 20))
    tray = tray.cut(cyl(3.0, -1, TRAY_T + 1, 0, 0)).cut(box(-h - 1, -h + 7, -h - 1, -h + 7, TRAY_T, 20))   # wires in; rain out at the low corner
    return s.union(roof(tray))


def windscreen():
    """Slides over the body round the mic port. Drawn solid; slice it with no walls and an open 12% gyroid fill."""
    return cyl(SCREEN_OD / 2, MIC_Z - SCREEN_L / 2, MIC_Z + SCREEN_L / 2).cut(cyl(BODY_OD / 2 + 0.2, 0, 500))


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


# ---- printed: post ---------------------------------------------------------------------------
def bushing():
    """Lifts a post: drops into 1/2 in PVC pipe, the nail drops into it, and one screw through the foot stops it turning."""
    s = cyl(FLANGE_D / 2, -8, 0).union(cyl((PIPE_ID - 0.4) / 2, -62, -8)).faces("<Z").edges().chamfer(1.0)
    return s.cut(cyl(NAIL_D / 2 + 0.25, -70, 10)).cut(cyl(SCREW_PILOT / 2, -7, 1, 0, -KEY_R))


PRINTED = {  # name: (maker, how many, rotation that puts it on the bed)
    "body": (body, "1 each", None),
    "sled": (sled, "1 each", ((1, 0, 0), 90)),
    "fin_cap": (fin_cap, "1 a dart", None),
    "sun_cap": (sun_cap, "1 a road post", None),
    "windscreen": (windscreen, "1 each", None),
    "bushing": (bushing, "1 a post on a pipe", ((1, 0, 0), 180)),
    "hanger": (hanger, "2 a drone", ((0, 1, 0), -90)),
    "shuttle": (shuttle, "2 a drone", ((0, 1, 0), 90)),
}


def on_bed(name, s):
    rot = PRINTED[name][2]
    if rot: s = s.rotate((0, 0, 0), rot[0], rot[1])
    b = s.val().BoundingBox()
    return s.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


# ---- bought parts, in the dart frame ---------------------------------------------------------
def _step(name): return cq.importers.importStep(str(OLD / name)).vals()


def solids(name): return [x for v in _step(name) for x in v.Solids()]


def nail(): return cyl(NAIL_D / 2, TIP_Z + 8, NAIL_TOP).union(cone(0.4, NAIL_D / 2, TIP_Z, TIP_Z + 8))


def cell(i=0): return cyl(CELL_D / 2, CELL_Z0 + i * (CELL_L + 2), CELL_Z0 + i * (CELL_L + 2) + CELL_L)


def boards():
    """Processor board (its mic and USB side faces the wall) with the radio board on 14 header pins behind it."""
    x = [s for v in cq.importers.importStep(str(HERE / "bought" / "xiao_nrf52840.step")).vals() for s in v.Solids()]
    # maker's frame: length along x with USB at +x, thickness along y with parts at +y, width along z
    a = cq.Location(cq.Plane(origin=(0, 0, 0), xDir=(0, 0, -1), normal=(1, 0, 0)))
    x = [s.moved(a) for s in x]
    pcb = max(x, key=lambda s: s.Volume()).BoundingBox()
    x = [s.moved(cq.Location(cq.Vector(-(pcb.xmin + pcb.xmax) / 2, PCB_Y - pcb.ymax, PCB_Z - (pcb.zmin + pcb.zmax) / 2))) for s in x]
    w = [s for s in solids("bought_xiao_wio_stack.step") if s.BoundingBox().zmin >= 6.99]
    b = cq.Location(cq.Plane(origin=(0, 0, 0), xDir=(0, 0, -1), normal=(0, -1, 0)))
    w = [s.moved(b) for s in w]; pcb = max(w, key=lambda s: s.Volume()).BoundingBox()
    return x + [s.moved(cq.Location(cq.Vector(-(pcb.xmin + pcb.xmax) / 2, PCB_Y - 1.25 - 3.6 - pcb.ymax, PCB_Z - (pcb.zmin + pcb.zmax) / 2))) for s in w]


def gasket(): return cq.Workplane("XZ", origin=(MIC_X, 20, MIC_Z)).circle(3.5).circle(2.0).extrude(20 - PCB_Y - 0.94).intersect(cyl(BODY_ID / 2, 0, 500))


def antenna(): return box(-5, 5, SPINE_Y0 + SPINE_T, SPINE_Y0 + SPINE_T + FPC[2], FPC_Z0, FPC_Z0 + FPC[0])


def panel(): return roof(box(-PANEL[0] / 2, PANEL[0] / 2, -PANEL[1] / 2, PANEL[1] / 2, TRAY_T, TRAY_T + PANEL[2]))


def screw():
    y0 = SKIRT_OD / 2
    s = cq.Workplane("XZ", origin=(0, y0, SCREW_Z)).circle(1.45).extrude(8)
    return s.union(cq.Workplane("XZ", origin=(0, y0 + 2.0, SCREW_Z)).circle(2.8).extrude(2.0))


def rows(kind="dart", cells=1):
    """(name, shape, colour, grams). Grams from volume x density, or the maker's figure."""
    g = lambda w, d: w.val().Volume() * d
    b, s, a, f = body(), sled(cells), nail(), windscreen(); c = fin_cap() if kind == "dart" else sun_cap()
    out = [("body", b, "body", g(b, PETG)), ("sled", s, "plate", g(s, PETG)), ("cap", c, "body", g(c, PETG)), ("nail", a, "metal", g(a, STEEL)),
           ("windscreen", f, "foam", g(f, PETG) * SCREEN_FILL), ("antenna", antenna(), "gold", 0.8), ("gasket", gasket(), "gasket", 0.1), ("screw", screw(), "metal", 0.6)]
    out += [("cell %d" % (i + 1), cell(i), "cell", CELL_G) for i in range(cells)]
    if kind == "post": out.append(("solar panel", panel(), "panel", g(panel(), SILICON)))
    return out + [("radio and processor boards", cq.Workplane("XY").add(cq.Compound.makeCompound(boards())), "board", 6.0)]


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
