"""Write STEP and STL for every printed part, plus the weight table the other models read.   python build.py"""
import json
import cadquery as cq
import parts as p

OUT = p.HERE / "out"; OUT.mkdir(exist_ok=True)
BED = (245, 245, 260)
info = {}
for name, (make, qty, _) in p.PRINTED.items():
    s = make(); flat = p.on_bed(name, s); b = flat.val().BoundingBox()
    cq.exporters.export(flat, str(OUT / f"{name}.step")); cq.exporters.export(flat, str(OUT / f"{name}.stl"), tolerance=0.03, angularTolerance=0.15)
    ok = s.val().isValid() and s.solids().size() == 1 and b.xlen < BED[0] and b.ylen < BED[1] and b.zlen < BED[2]
    g = s.val().Volume() * p.PETG * (p.SCREEN_FILL if name == "windscreen" else 1)
    info[name] = dict(quantity=qty, grams=round(g, 1), box_mm=[round(v, 1) for v in (b.xlen, b.ylen, b.zlen)], one_valid_solid_that_fits=ok)
    print(f"{name:10s} {qty:20s} {g:5.1f} g   {b.xlen/25.4:.2f} x {b.ylen/25.4:.2f} x {b.zlen/25.4:.2f} in   solids {s.solids().size()}  ok {ok}", flush=True)

EXTRA = 3.0                                            # wire, plug, glue, tape, sound vent, zip tie: est., at mid-body
kits = {}
for kit, kind, cells in (("dart", "dart", 1), ("dart, two cells", "dart", 2), ("road post", "post", 1), ("road post, two cells", "post", 2)):
    R = p.rows(kind, cells); parts = []
    for n, s, c, g in R:
        b = s.val().BoundingBox(); parts.append(dict(name=n, grams=round(g, 1), z=round(s.val().Center().z if n != "radio and processor boards" else p.PCB_Z, 1), z0=round(b.zmin, 1), z1=round(b.zmax, 1)))
    parts.append(dict(name="wire, glue, vent", grams=EXTRA, z=190., z0=180., z1=200.))
    M = sum(q["grams"] for q in parts); cg = sum(q["grams"] * q["z"] for q in parts) / M; top = max(q["z1"] for q in parts); L = top - p.TIP_Z
    kits[kit] = dict(grams=round(M, 1), oz=round(M / 28.35, 2), length_in=round(L / 25.4, 1), stands_in=round(top / 25.4, 1), balance_from_tip_in=round((cg - p.TIP_Z) / 25.4, 1), balance_share=round((cg - p.TIP_Z) / L, 3), parts=parts)
    print(f"{kit:22s} {M:6.1f} g {M/28.35:5.2f} oz  {L/25.4:.1f} in long, stands {top/25.4:.1f} in, balances {(cg-p.TIP_Z)/L:.0%} of the way up")
    if cells == 1:
        asm = cq.Assembly(name=kind)
        for n, s, c, g in R: asm.add(s, name=n.replace(" ", "_"))
        asm.export(str(OUT / f"{kind}.step"))
rack = 2 * (info["hanger"]["grams"] + info["shuttle"]["grams"] + 9.0) + 8.0    # two servos; ties and leads est.
sheet = dict(kits=kits, rack_g=round(rack, 1), rack_oz=round(rack / 28.35, 2), mic_height_in=round(p.MIC_Z / 25.4, 1), nail_in_ground_in=round(-p.TIP_Z / 25.4, 1), printed=info)
(OUT / "sheet.json").write_text(json.dumps(sheet, indent=1), encoding="utf-8"); print("rack", sheet["rack_oz"], "oz; mic", sheet["mic_height_in"], "in up")
