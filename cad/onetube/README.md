---
title: The new post and dart
nav_primary: 1.9
permalink: /cad/onetube/
---

# One printed body: solar road post, dart and rack

Redrawn 2026-12-23. **Nothing here has been printed, dropped, flown or left outside.** Weights come from the drawn parts; battery, sun and landing figures come from models that haven't been checked against hardware.

<div style="display:flex;flex-wrap:wrap;gap:12px">
<img src="renders/post.png" alt="The solar road post: a printed body with a tilted solar panel on top and a nail in the ground" style="flex:1 1 260px;min-width:0;max-width:100%">
<img src="renders/dart.png" alt="The dart: the same printed body with fins in place of the solar panel" style="flex:1 1 260px;min-width:0;max-width:100%">
</div>

## What it is

One printed body does both jobs. The cap on top decides which: a **sun cap** holds a solar panel and makes a road post, a **fin cap** makes a dart.

| | Road post | Dart |
|---|---|---|
| Printed parts | 4: body, sled, sun cap, windscreen | 4: body, sled, fin cap, windscreen |
| Printed weight | 3.8 oz | 3.4 oz |
| Total weight, one cell | 7.85 oz | 6.4 oz |
| Total weight, two cells | 9.6 oz | 8.1 oz |
| Height above ground | 15 in | 13 in |
| Mic height | 7.6 in | 7.6 in |
| Fasteners | 1 screw, 1 zip tie | 1 screw, 1 zip tie |

There's no tube to buy, cut or drill, and no jig. Every part prints without support on a 10 in bed.

![Inside the body](renders/inside.png)

## Parts to buy for one road post

| Part | About | Note |
|---|---|---|
| Seeed XIAO nRF52840 **Sense** | $15.90 | the Sense has the mic and a tilt sensor on the board |
| Wio-SX1262 for XIAO | $4.99 | plugs on with 14 header pins |
| 3,500 mAh 18650 cell, leads and plug | $7 | room for two |
| 5 V, 100 mA epoxy panel, 2.75 in square | a few dollars | **measure it**, then set `PANEL` in `parts.py` |
| 1N4733A zener and 1N5819 Schottky diode | under $1 | see the wiring below; don't leave them out |
| 40d common nail, 5 in | under $1 | snip the head off |
| M3 x 8 self-tapping screw, zip tie, epoxy, foam scrap | under $1 | |
| Matt PETG, about 4 oz | $2-3 | matt, so it doesn't shine |

That's about **$35** a post before labour. The panel and small parts are estimates.

## Solar wiring

🛑 **Never wire a bare panel to the board's 5 V pin.** That pin also feeds the processor's USB input, which is rated for 5.8 V at most. Panels sold as "5 V" can reach 6 to 8 V in sun when the cell is full.

1. Solder the zener across the panel's two wires, stripe to plus. It holds the panel to about 5.1 V.
2. Run panel plus through the Schottky diode to the board's 5 V pin, stripe towards the board.
3. Panel minus goes to GND. The cell goes to the board's battery pads.

The charger is already on the board. It can't tell when the cell is freezing, so the firmware has to hold charging to the slow 50 mA setting below 32 °F.

## Build

1. Print `body` standing up, `sled` flat, and the cap skirt-down in PETG, 3 walls.
2. Print `windscreen` with **no walls, no top or bottom, and 12% gyroid fill**. It comes out as an open sponge.
3. Epoxy the nail into the body. It stops against a solid 1/4 in floor, so it can't reach the cell.
4. Put the foam gasket on the board's mic. Zip-tie the boards to the sled and stick the antenna on its strip.
5. Drop in a foam pad and the cell, plug it in, and slide the sled down. For two cells, snap the leg off the sled first.
6. Fit the cap and drive the one screw. Slide the windscreen over the mic hole.
7. Push the nail into the ground with the panel facing south.

To raise a post, drop `bushing` into 1/2 in PVC pipe and the nail into the bushing. A second screw through the foot stops it turning.

**Rack:** two `hanger` and two `shuttle` prints (3.6 oz in all), two SG90 servos, eight zip ties.

## Why each choice

- **Panel at 60°, not flat.** A flat panel failed every winter in the sun model because of snow and low sun. Tilted and in the open, it ran 11 winters without a dead day in Pennsylvania and in eastern Ukraine, though Ukraine's worst winter took the cell down to 27%.
- **nRF52840, not ESP32-S3.** About 31 days on one cell with no sun, against 3 to 5. No panel this size can carry the ESP32.
- **The detector has to fit the smaller processor.** As first written it needed 108% of it. Rewritten in whole numbers and run once a second instead of twice, it needs about 36%, counted in an emulator. On recordings it hears as well.
- **Board mic, no mic board.** One part and four wires fewer.
- **Thicker wall at the foot.** That's where a crooked landing bends the body.

## What isn't settled

- **Shade.** Under trees the panel fails. Use two cells there and plan on swapping them.
- **Frozen ground or gravel would probably break a dart.** The model gives 0.8 times the strength needed, against 2.5 in hard soil and 8.4 in soft soil.
- **Real current draw.** The battery table uses data sheet figures. Measure a board first: at half as much again, eastern Ukraine would have dead days in 6 winters of 11.
- **The antenna sits behind the panel.** Its closest gap is over 1/4 in; range hasn't been tested.
- **The printed windscreen** hasn't been compared with foam.
- **No firmware yet** for this board. The detector is ready for it; the microphone, radio and sleep code aren't written.
- **One post or two.** Two posts that must agree give about one false alarm a week in recordings, against about 34 for one. See [how the detector does](../../research/datasets.html#two-posts-that-must-agree).
- **Tip dart, fiber spool and base box** aren't drawn and aren't part of the first product. The base is the same two boards on a USB cable to a phone or laptop.

## Run it

- `build.py` writes `out/`. The full `dart.step` and `post.step` are too big to keep in git, so run it to get them.
- Checks: `check_dart.py dart`, `check_dart.py post`, `check_dart.py prints`, `check_rack.py`, and `check_drone.py <x500v2-frame.brep> front|rear`. All 97 pass. Run them side by side.
- `render.py inside|sled|print|post|dart` draws the pictures. Its rack and drone views still draw the old tube design.
- Models: `tools/sensormodel/power_budget.py` (battery), `solar_sim.py` (sun), `real_audio.py` (detector).

`bought/xiao_nrf52840.step` is Seeed's own board model, trimmed.
