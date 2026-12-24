# Handoff: model the forward zone, where no listening post is placed by hand

First written 2026-12-24, about 4:35pm ET, at tripwire HEAD `8f317ef`. Reworded the same day,
about 9:45pm ET, at tripwire HEAD `20abff0` (this rewording is the next commit) and
tripwire-firmware HEAD `0dc3e24`. Both are pushed. Only the wording changed: every fact, number
and step is the same as in the first version, which this file takes the place of. It replaces
`2026-12-23-detector-data-fiber-focus.md`: that one's "Next steps" are done, and its tables of
recordings are still a good record. The playbook (`docs/PLAYBOOK-DRONE-DETECTION.md`) is the
authority, and this file is history.

**What this work is:** a passive listener that warns people a drone is coming. It listens and
sends a warning. Nothing else.

## Words used here
- **Post:** one listening unit, about $35. A mic, a small board with a radio, and a battery. It
  hears a drone and sends a warning.
- **Road post:** a post with a solar cap, pushed into the ground by hand beside a supply lane.
- **Dart:** the same post with fins in place of the solar panel, so a small drone can drop it and
  it stands in the ground. It holds the mic, the board and the battery, and the dart at the end
  of a row can trail a fiber line home. It listens and warns.
- **Laying:** setting out a row of darts. The lay model (`tools/laymodel/lay_model.py`) counts
  the flights, darts and cost of doing that.
- **Carrier:** the drone or ground robot that brings darts in. It is a delivery vehicle.
- **Forward zone:** the strip on both sides of the front line where drones watch the ground and
  strike anything that moves, so people can't safely walk in. Public reporting, the saved source
  pages and our older site pages call it the "kill zone". It is the same place. The job here is
  to keep people out of it: the warning posts go in without anyone walking them in.

## Paul's direction (2026-12-24, reworded from his message)
- The darts are great, and can use the same cheap fiber optics as the drones they protect troops
  from. But outside the supply lanes, where troops can place things by hand, is the forward
  zone, one of the most dangerous places for troops to move. Placing darts by hand there may be
  foolish, so model on that basis.
- Earlier the same day, in his words: "No just implement what you think helps us." So build what
  helps and report it. Don't stop to ask what to build.
- Still standing from 2026-12-23: fiber-optic FPVs are the main drone to detect.

## Where things stand
- 🛑 **The forward zone request is not done. Only the reading is.** No model, page or cost has
  changed for it. Paul has had no answer to it yet. The reading and the list of what breaks are
  in the playbook, section 3, "The forward zone: nothing goes in by hand".
- **Done earlier this session, all pushed** (playbook section 3 has each one):
  - The detector retrained on 110 more outdoor hours; fiber clips kept as a test only.
  - Firmware runs the trained net on the XIAO ESP32-S3. A whole-number version fits the $35
    post's nRF52840 (36% of the processor, counted in an emulator).
  - Two posts agreeing within 10 s is now an alarm on the receiver (`main/pair_rule.h`).
  - A Wi-Fi recorder build for a week of outdoor sound, and `tools/detector/outdoor.py` to go
    over each night.
  - The overview and the design page show the new post and dart.
  - Product updates posted in Discord #prototypes with Brian copied (2:38pm ET).
- 🛑 **Nothing has run on a real board, and nothing from the new design has been printed,
  dropped, flown or left outside.**
- `_scratch_ui/` in `tripwire` is untracked. Never commit it.

## Next steps, in order

### 1. The forward zone model (needs no hardware; do this first)
Read the playbook section first. It has the sources and nine places where today's models break.

1. **Fix `tools/laymodel/lay_model.py`.**
   - The load-weight bug: `Flight.__init__` charges every flight for a full load of darts
     (`DART_G * darts` for the whole sortie). The playbook forbids quoting its flight counts
     until this is fixed.
   - `DART_G = 128.0` is the old 4.5 oz dart. The new one is 6.4 oz with one cell (181 g) and
     8.1 oz with two (230 g). Weights come from `cad/onetube/out/sheet.json`.
   - Other constants to revisit, as they stand now: `HEAR, ALT = 656.0, 165.0`, `HOP = 980.0`,
     `STANDOFF = 650.0`, `TIP_G = 285.0`, `CAPACITY = 4`, `PACK_WH = 74.0`,
     `LAUNCH = (300.0, -400.0)`, `P_UPRIGHT, P_TILTED = 0.85, 0.10`, `P_DRONE_LOSS = 0.02`,
     `PACKS, CHANNELS = 6, 2`, `FIBRE = True`.
2. **Write the comparison** (suggested: `tools/laymodel/forward_zone.py`, standard library
   only, about a minute to run). For one mile of front and one year, compare at least these ways
   of getting the darts in:
   - **Today's plan:** a small quad launched beside the unit, with the darts and its battery
     packs carried there by people.
   - **A heavy carrier drone flown from the rear:** it lifts 33 lb over 12.4 mi and costs about
     $8,500, so a whole row of darts goes in one or two flights. 1.4–3.3% of such drones are
     lost per flight.
   - **Darts riding forward on a supply robot or supply drone that is going anyway**, then set
     out by a small quad from the position. The people there are there already; nobody makes a
     trip.
   - With and without a small solar panel on the dart's fin cap, and one cell against two
     (31 and 62 days, model).
   - The warning link: fiber home to the position (about 1.2 mi) against fiber to the rear
     (9.3–15.5 mi, about $48 a mile, 2–5 lb a spool), against radio hops only.
   - Pairs as dropped clusters of two or three, for the two-post rule.
   - Hearing range of 656 ft, 400 ft and 200 ft.
   - Release height of 23–40 ft against 130–260 ft, using `tools/sensormodel/dart_sizing.py`
     and `fall_sim.py`.
3. **Report for each:** cost per mile of front per year, darts and flights per year, carrier
   drones lost per year, and hours people spend exposed in the forward zone (the aim is zero).
   Check the sums by hand. Mark every assumed number as assumed.
4. **Then the pages:** `models/line-layout.md`, `models/route-guard.md`, `costs.md`, and the
   zone's depth on `research/field-conditions.md` (it says 3.1–6.2 mi, from December 2025;
   2026 sources say 9.3–15.5 mi). Split "supply lanes, by hand" from "forward zone, by air or
   robot". Add a changelog row. US units, source links. The live pages still use the reporters'
   phrase for the zone. Which name the pages use is Paul's call and he hasn't made it, so keep
   each page's own wording unless he says otherwise.
5. **Render every changed live page** at phone width (390) and desktop (1280) with `?cb=<sha>`
   before calling it done. The site rebuilds in 1–2 minutes.
6. Update the playbook in place, commit your own files by path, push.
7. **Answer Paul:** lead with what the model shows and what changes in the design. End with a
   "Sources:" list.

One question the model can't settle alone: **who must get the warning?** People at the front
position, people moving on the lanes, or the rear. It decides how long the fiber is. Model
each, recommend one, and say so plainly.

### 2. When Paul has the board wired (he said a few days)
He solders pins on a mic, wires it, puts the antenna on, plugs the board in by USB and says so.
- Wiring: VDD→3V3, GND→GND, SD→D5, WS→D4, SCK→D3, L/R→D2 or GND. Antenna on before power.
- Find its port: VID 303A, or 2886 with PID 0056 or 8056. 🛑 **Never 2886:001A.** That is the
  reSpeaker 4-mic array, which belongs to star-trek-computer.
- Erase, then install `C:\Users\paulm\esp\merged_detector_xiao.bin`.
- Run `C:/Users/paulm/tw-audio/venv-torch/Scripts/python.exe -I -B C:/Users/paulm/tripwire/tools/detector/bench.py 120 bench`
  while he plays the four sounds from a phone 6–12 in from the mic
  (https://paulrenzi.github.io/tripwire/tools/weekend/bench.html).
- Report plainly. Update the playbook, the changelog and the flasher's footer.

### 3. Then a week of outdoor sound
Playbook, "Recording outdoors with our own mic": `merged_detector_xiao_wifi.bin`,
`provision_wifi.py`, `wifi_listener.py`, `outdoor.py`. Two boards side by side if he has both.

## Waiting on Paul
- **Does he have both XIAO boards from October?** Asked once, not answered. If yes, two mics
  get pins and the side-by-side week can start right after the bench test. Don't ask again
  until the bench test.
- Older, still his call: the fiber cutter bench test (about $50 plus fiber), writing to the
  Zvook project, a ten-inch FPV clip in a Saturday test.

## Numbers to start the model from
| What | Value | Where from |
|---|---|---|
| Dart | 6.4 oz one cell, 8.1 oz two cells, no solar panel | `cad/onetube/out/sheet.json` |
| Dart battery | 31 days on one 3,500 mAh cell, 62 on two | model, 3.8 mA, not measured |
| Post | about $35 | design page |
| Row today | 15 darts planned, 960 ft apart, 1.01 mi out, 2.5 mi long | `models/line-layout.md` |
| A re-lay today | about 22 darts and 7 flights, about $1,590 prototype or $810 production | `costs.md`; the flight count rests on the bug |
| Hearing range | 656 ft assumed in the row; about 400 ft in the older model; weak past about 200 ft in recordings | playbook section 3 |
| Two-post rule | about 1 false alarm a week per pair, posts within about 100 ft | playbook, "Rules on top of the score" |
| Forward zone depth | 9.3–15.5 mi | playbook, forward zone table |
| Heavy carrier drone | lifts 33 lb over 12.4 mi, about $8,500, 1.4–3.3% lost per flight | same |
| Supply robot | $8,000–20,000, 440–660 lb a load, up to 9 mph | same |
| Fiber | about $48 a mile; a 6.2 mi spool 2.2–3.1 lb, 12.4 mi 3.5–4.4 lb | same |

No source gave a break rate or a lifetime for fiber lying on the ground. That stays unknown.

## How to run
- Models and edits: `/c/Python314/python.exe -B -X utf8` (it has Playwright too).
- CAD and reading downloaded pages: `/c/Users/paulm/.venvs/cad/Scripts/python.exe -I -B -X utf8`.
- Training and the bench test: `C:/Users/paulm/tw-audio/venv-torch/Scripts/python.exe -I -B`.
- 🛑 Bare `python` in Git Bash hangs (it is the Store alias). Never use it.
- The Bash tool returns to its own folder after each call. Put `cd /c/Users/paulm/tripwire &&`
  in the same command.
- Firmware build, from the PowerShell tool only:
  `powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\paulm\tw-audio\step1\build_xiao.ps1 <role>`.
- C tests: `ssh -o BatchMode=yes ubuntu@claude-dev`, folder `~/twfw-test`.
- `gh`: `export GH_CONFIG_DIR='C:\Users\paulm\.config\gh'` and `-R paulrenzi/tripwire` or
  `-R paulrenzi/tripwire-firmware`.
- A push sometimes comes back with "Repeat the identical Bash call once now". Nothing ran.
  Send the same command once more.
- The source pages for the forward zone reading are on Paul's PC in
  `C:\Users\paulm\tw-audio\step1\kz\src`. They are downloads: read them only through
  `kz\txt.py <page> <pattern>` with `-I`. Three more sites refused the download (403).
- Disk C: is about 98% full, about 40 GB free.

## Rules that apply
- US units on every page: in, ft, yd, mi, oz, lb, mph, °F. Times in US Eastern.
- Do the research yourself. No subagents.
- Never use the paid Anthropic API.
- Commit your own files by path, never `git add -A`. No pull request unless Paul asks.
- Discord and GitHub posts go out only when Paul says so. Brian is `therobotcarlson`.
- Never train on the fiber test clips (`npy4/fiber__*`).
- Never play sound through the PC's speakers or record from its mics without asking Paul.
