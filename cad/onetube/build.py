"""Write STEP and STL for every printed part, the assembled dart, and the weight table.   python build.py"""
import json
from concurrent.futures import ThreadPoolExecutor
import cadquery as cq
import parts as p

OUT = p.HERE / "out"; OUT.mkdir(exist_ok=True)
BED = (245, 245, 260)
info = {}
for name, (make, qty, _) in p.PRINTED.items():
    s = make(); flat = p.on_bed(name, s); b = flat.val().BoundingBox()
    cq.exporters.export(flat, str(OUT / f"{name}.step")); cq.exporters.export(flat, str(OUT / f"{name}.stl"), tolerance=0.03, angularTolerance=0.15)
    ok = s.val().isValid() and s.solids().size() == 1 and b.xlen < BED[0] and b.ylen < BED[1] and b.zlen < BED[2]
    info[name] = dict(quantity=qty, grams=round(s.val().Volume() * p.PETG, 1), box_mm=[round(v, 1) for v in (b.xlen, b.ylen, b.zlen)], one_valid_solid_that_fits=ok)
    print(f"{name:10s} {qty:24s} {info[name]['grams']:5.1f} g   {b.xlen/25.4:.2f} x {b.ylen/25.4:.2f} x {b.zlen/25.4:.2f} in   solids {s.solids().size()}  ok {ok}", flush=True)

rows = p.dart_rows(); extra = 3.0                      # wire, plug, glue, tape, sound vent, zip tie: est., at mid-tube
M = sum(r[3] for r in rows) + extra
cg = (sum(r[3] * r[1].val().Center().z for r in rows) + extra * 200) / M
asm = cq.Assembly(name="dart")
for n, s, c, g in rows: asm.add(s, name=n.replace(" ", "_"))
asm.export(str(OUT / "dart.step"))
print("\nweights, g:", {r[0]: round(r[3], 1) for r in rows})
L = p.PIN_Z + p.TONGUE_W / 2 - p.TIP_Z
rack = 2 * (info["hanger"]["grams"] + info["shuttle"]["grams"] + 9.0) + 8.0    # two servos; ties and leads est.
sheet = dict(dart_g=round(M, 1), dart_oz=round(M / 28.35, 2), length_in=round(L / 25.4, 1), balance_from_tip_in=round((cg - p.TIP_Z) / 25.4, 2),
             balance_share=round((cg - p.TIP_Z) / L, 3), balance_above_ground_mm=round(cg, 1), rack_g=round(rack, 1), rack_oz=round(rack / 28.35, 2),
             stands_in=round((p.PIN_Z + 7) / 25.4, 1), mic_height_in=round(p.MIC_Z / 25.4, 1), nail_in_ground_in=round(-p.TIP_Z / 25.4, 1), printed=info, weights_g={r[0]: round(r[3], 1) for r in rows})
(OUT / "sheet.json").write_text(json.dumps(sheet, indent=1), encoding="utf-8")
print({k: v for k, v in sheet.items() if k not in ("printed", "weights_g")})
