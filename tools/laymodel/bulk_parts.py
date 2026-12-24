"""What a forward-zone dart costs on bulk parts from China, 1,000 at a time, before shipping and duty.

    py bulk_parts.py

LISTED marks a seller's asking price found 2026-12-24, not a quote; nobody has been contacted. EST marks our estimate.
The Alibaba and made-in-china pages show tiers; the tier for about 1,000 pieces is used, and the dearer end of a range.
"""
A, M = "https://www.alibaba.com/product-detail/", "https://"
PARTS = [  # part, today $, bulk $, kind, source
    ("Processor board, nRF52840 (today: XIAO Sense, with mic and tilt sensor)", 15.90, 3.49, "LISTED", "alibaba.com listing 1601439610830 at $2.36-2.40 and another at $3.19-3.49; other sellers ask $4.95-10"),
    ("Radio module, SX1262", 4.99, 3.40, "LISTED", A + "868MHz-915MHz-LoRa-module-with-Semtech_1600846096751.html; a second page for it says $5.10"),
    ("Microphone chip", 0.0, 1.55, "LISTED", A + "Hot-sale-MSM261D3526H1CPM-Original-supply_1600740232190.html"),
    ("Tilt sensor chip, LIS2DH12", 0.0, 0.76, "LISTED", "lcsc.com C110926 at 1,000"),
    ("Carrier board, soldered", 0.0, 2.10, "LISTED", M + "hongzhou2.en.made-in-china.com/product/WwOExKTPALVZ/"),
    ("One 3,500 mAh 18650 cell", 6.00, 2.50, "LISTED", M + "www.made-in-china.com/price/18650-battery-cell-price.html, $1.41-2.23 seen; allow 2.50 for a real one"),
    ("Printed body, sled, fins, windscreen", 3.00, 2.00, "EST", "3.4 oz; a mould would be about $1 plus $300-5,000 once"),
    ("Antenna, nail, foam, screw, wire, diodes", 2.11, 1.30, "EST", ""),
    ("Assembly and test", 5.00, 2.50, "EST", "a carrier board takes out most of the hand wiring"),
]
CELL2 = (6.00, 2.50)          # the second cell
D_USD = 3.83                  # single-use D cell, ER34615. LISTED at 1,000: ewtbattery.en.made-in-china.com/product/hOJmlbQxIzVU/ (Pkcell lists $3.50)
PANELS4 = (6.50, 2.60)        # four 53 x 30 mm, 5 V, 30 mA panels. LISTED $0.65 at 1,000 (Alibaba 60762863566); another seller $1.10, another $0.31
DRONE = [("10 in drone, complete: frame, 3115 motors, 60 A stack, camera and video", 189, "LISTED, 10 at a time: sunlipo.en.made-in-china.com/product/KpYrOWbGXScA/"), ("Flight pack", 70, "EST"),
         ("Flow and range sensor, MTF-01P", 42, "LISTED"), ("Confirm radio", 20, "EST"), ("GPS", 14, "EST"), ("Release", 5, "EST")]   # against $920 for the X500 V2 kit with a pack
FIBER_END = [("Laser with a fiber lead, 1310 nm", 9.0, "LISTED, 2 or more"), ("Spool and driver", 2.0, "EST")]   # against $15; the fiber itself stays $48 a mile
TODAY = {1: 37.0, 2: 43.0}    # forward_zone.py's DART_USD

if __name__ == "__main__":
    import forward_zone as fz
    old, new = sum(p[1] for p in PARTS), sum(p[2] for p in PARTS)
    for p in PARTS: print("%-75s $%5.2f  $%5.2f  %s" % p[:4])
    print("%-75s $%5.2f  $%5.2f" % ("One cell, no panels", old, new))
    assert abs(old - TODAY[1]) < .01 and TODAY == fz.DART_USD, old
    assert abs(new - fz.BULK_DART_USD[1]) < .01 and abs(new + CELL2[1] - fz.BULK_DART_USD[2]) < .01, new
    assert sum(p[1] for p in DRONE) == fz.KITS["bulk"]["quad"] and sum(p[1] for p in FIBER_END) == fz.KITS["bulk"]["spool"]
    d = new - PARTS[5][2] + D_USD; assert abs(d - fz.BULK_DART_USD["D"]) < .01, d
    assert PANELS4[1] == fz.KITS["bulk"]["set"] and PANELS4[0] == fz.PANELS_USD
    print("%-75s $%5.2f  $%5.2f" % ("Two cells, four panels", old + CELL2[0] + PANELS4[0], new + CELL2[1] + PANELS4[1]))
    print("%-75s $%5.2f  $%5.2f" % ("One cell, eight panels", old + 2 * PANELS4[0], new + 2 * PANELS4[1]))
    print("%-75s %6s  $%5.2f" % ("Two cells, eight panels", "", new + CELL2[1] + 2 * PANELS4[1]))
    print("%-75s %6s  $%5.2f" % ("Single-use D cell, four panels", "", d + PANELS4[1]))
