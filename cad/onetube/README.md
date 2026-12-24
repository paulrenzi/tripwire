# One-tube dart, rack and road post

Drawn 2026-12-23 to replace `cad/gpt61`. **Nothing here has been printed, dropped or flown.** Weights come from the model's geometry; landing, battery and flight figures come from uncalibrated models.

![Four darts on an X500](renders/drone.png)

## What it is

| | Old design (`gpt61`) | This one |
|---|---|---|
| Printed pieces a dart | 10 | **3**: nose, sled, cap |
| Fasteners a dart | 3 screws, 3 inserts, 3 ties | **1 screw**, 1 zip tie |
| Dart | 5.91 oz | 5.78 oz |
| Rack for four | 6.47 oz | **3.61 oz** |
| How it is dropped | flat | hanging point-down |
| Road post | separate stake parts | the same dart in a pipe, plus one bushing |

A clear lamp-guard tube holds everything. The nose is glued in and carries a nail and the cell. The sled carries the boards, mic and antenna, and slides out when the one screw is removed. The cap is the rain lid, the fins and the hanging eye.

## Why each choice

- **One mic, no array.** Push every other dart about 200 ft forward and the order they hear a drone gives in or out: right 97-98% of the time in `tools/sensormodel/inout_sim.py`. A straight row is a coin toss.
- **Dropped point-down.** Worst landing tilt in the model is 7-21 degrees in 0-20 mph wind if the drone drifts with the wind as it lets go. The old dart, dropped flat, came out at 32-83 degrees in 0-15 mph.
- **Hanging, not carried flat.** Hanging costs drag: 6 flights instead of 5 for 16 darts. Load 3 at a time for a mile-out row.
- **Lower antenna and mic (11 in, was 20 in).** Hearing range now sets the spacing at about 400 ft, well inside the radio's planned 980 ft.
- **Nail head snipped off.** The nail stops against a solid 1/4 in floor, so a hard landing cannot push it into the lithium cell.
- **nRF52840 board, not ESP32-S3.** Same kit footprint. Listening all the time: about 12-18 days a cell against 2-4 (`power_budget.py`, estimates). The firmware has to be ported. The ESP32 boards already bought fit for testing.

## Parts to buy for one dart

| Part | Note |
|---|---|
| T8 lamp guard, clear, 48 in | makes 3 darts. **Measure inside and outside diameter first** |
| 40d common nail, 5 in | snip the head off |
| 18650 cell with leads and plug | road post takes 3 |
| Seeed XIAO + Wio-SX1262 kit, INMP441 mic board | |
| M3 x 8 self-tapping screw, zip tie, epoxy | |
| Open-cell foam ring 2 in across, stick-on sound vent | goes over the mic hole |

## Build

1. Measure the tube. Put its two diameters in `parts.py` (`TUBE_OD`, `TUBE_ID`) and run `build.py`.
2. Print `fit_gauge`. The small ring must slide in the tube and the large one over it.
3. Print `nose`, `sled` and `cap` in PETG, 4 walls. No supports.
4. Cut the tube to 16 in. Slip on `drill_jig` and drill 1/8 in (screw) and 5/32 in (mic).
5. Epoxy the nail into the nose, then the nose into the tube.
6. Tape and tie the boards to the sled, mic on its rails, antenna on the strip.
7. Drop in the foam pad and cell, plug it in, slide the sled down, fit the cap, drive the screw.
8. Stick the vent over the mic hole and slide the foam ring over it.

**Rack:** two `hanger` and two `shuttle` prints, two SG90 servos, eight zip ties. The X500's front platform and rear camera bracket come off, and the GPS mast screws to the front hanger.

**Road post:** drop `bushing` into a length of 1/2 in PVC pipe, then the dart's nail into the bushing.

## Check with calipers

Tube diameters; the servo horn's end hole (must be about 0.47 in from centre); mic board size; the kit antenna's size.

## Not settled

- **Whether it lands upright.** Only a drop test answers that.
- **Does the drone fly well with darts swinging?** Not modelled.
- **The optical-flow sensor** may see the hanging darts. It has to sit where they block least, and be tested with darts on.
- **The clear tube shines.** Paint the inside matt with non-metallic paint.
- **Tip dart, fiber spool and base box are not drawn.** Their electronics have not been chosen.

## Run it

`build.py` writes `out/`. `check_dart.py`, `check_rack.py` and `check_drone.py <x500v2-frame.brep> front|rear` run the 86 checks. `render.py` draws the pictures.
