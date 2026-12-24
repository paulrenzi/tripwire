# Playbook: drone detection (tripwire)

The current authority for how the tripwire software is built and how to debug it.
Handoffs in `_handoff/` are history; this file is current. Edit a rule in place when it
changes; don't append dated sections. The site doesn't publish it (`docs/` is excluded in
`_config.yml`), but the repo is public, so **anyone can read this file on GitHub**.

Design and plan: `build-software.md` (the I1/I1a/I2/I3 specs) and `build-software-plan.md`
(the phases). Hardware: `cad/onetube/README.md` is current. `build-hardware.md`,
`build-3d.md`, and the package and parts prices on `costs.md`, still describe the older 4-mic dart. The yearly
costs, `models/line-layout.md` and `models/route-guard.md` are on the forward-zone basis (section 3).

## 1. Repos

| Repo | Path on the PC | What it holds |
|---|---|---|
| `tripwire` (public, GitHub Pages at paulrenzi.github.io/tripwire) | `C:\Users\paulm\tripwire`, branch **main** | research notes, the specs, this playbook, handoffs, the CAD, the models, the flasher and logger, and the `worker/` that stores logger sessions |
| `tripwire-firmware` (public) | `C:\Users\paulm\tripwire-firmware` | Batear's firmware plus our `tw_codec` component and the nonce fix |
| `tripwire-tools` (PRIVATE) | `C:\Users\paulm\tripwire-tools` | Python codec, shared test vectors, relay simulator, reports |
| `tripwire-display` (PRIVATE) | `C:\Users\paulm\tripwire-display` | README only so far; will be one HTML file |

- Visibility was read from GitHub 2026-12-23. Check it again with
  `gh repo view paulrenzi/<repo> --json visibility` before relying on it.
- `C:\Users\paulm\drone-detection-research` is a stale clone of `tripwire` under its old name.
  Don't work in it. Don't delete it either: it holds vendor CAD that git doesn't, such as
  `cad/gpt61/sources/x500v2-frame.brep`, which `check_drone.py` needs.
- 🛑 **`tripwire-firmware` is a COPY of `batear-io/batear`, not a GitHub fork.** Batear's
  full history is in it (upstream base `5908f0e`) and the remote `upstream` points at Batear.
- 🛑 **Never open a PR to Batear without asking Paul.** An upstream PR needs a real GitHub
  fork; that is also Paul's call.
- Batear's "Deploy Docs" workflow is **disabled** in the copy (it would publish to
  docs.batear.io). "Publish Firmware" still runs on push to main and makes a
  `firmware-latest` prerelease, which is public because the repo is.

## 2. Architecture

### 2.1 The packet (I1 + I1a)

40 bytes on air: `[8 B nonce][16 B ciphertext][16 B GCM tag]`, AES-128-GCM.

- **Nonce (I1a):** `[u16 sender_id][u16 boot][u32 counter]`, little-endian.
  IV (12 B) = `key[0:4] + nonce`.
- **boot** lives in NVS (namespace `lora_nonce`, key `boot`). At start-up the firmware
  reads it, adds 1, and **persists the new value before the first transmit**. If the write
  fails, or boot would reach 0xFFFF, the listener refuses to transmit (task suspended).
  This is deliberate: a repeated (key, IV) breaks GCM completely.
- **counter** starts at 0 each boot. After 0xFFFFFFFF the transmit state moves to
  boot + 1 with counter 0 and tells the caller to persist the boot (`persist_boot`).
- **Plaintext (16 B, LE):** listener_id u16, type, age_ds u16, hops, f0_bin, rms_db, conf,
  dur_s, vbat_cv, temp_c, rssi_hint, tag_boot, tag_ctr, flags.
- **Replay check:** a receiver accepts only a strictly newer (boot, counter) per sender.
- **The nonce's sender_id must equal the plaintext listener/device id**, or the packet is
  rejected.

**Why the fix existed:** Batear's original nonce could repeat across reboots under the
same key (the defect is described in `tripwire-firmware/main/lora_crypto.h`). Fixed in
`tripwire-firmware` 9503e25, in both the detector and the gateway.

### 2.2 Relaying (I2)

- A relay **re-encrypts under its own nonce** (its own sender_id, boot, counter). So a
  relayed copy does *not* carry the origin's nonce.
- The alert's identity survives in the plaintext: **dedup key = (origin listener_id,
  tag_boot, tag_ctr)**, where the tag bytes are the origin's boot and counter, low byte
  each. This closed a spec gap: I2 rule 2 used to dedup on the origin's nonce, which a
  relay can't see.
- On relay: age saturates at 65535, hops capped at `TW_HOPS_MAX` (63; `HOPS_MAX` in
  Python), `rssi_hint = max(hint, clamp(-rssi, 1, 255))`.
- **Relay rule:** relay once; wait 100–600 ms, shorter the weaker the alert was heard,
  plus up to 50 ms jitter; **cancel only after hearing two more copies** (Paul,
  2026-10-19; Meshtastic cancels on one); check the channel before sending and re-draw
  the wait if busy.
- **Hop cap is 63** everywhere: the spec (`build-software.md` rule 4), `TW_HOPS_MAX`,
  Python `HOPS_MAX`, and the simulator's default `hop_limit` (raised 2026-10-19,
  firmware 692b51d, tools da93d01). The `relay_saturates` vector holds hops at 63.

### 2.3 Code map

| Piece | C (firmware) | Python (tools) |
|---|---|---|
| API | `components/tw_codec/include/tw_codec.h` | `tripwire/codec.py` |
| Implementation | `components/tw_codec/tw_codec.c` (pure C) | same file |
| AES-GCM | hook `tw_gcm_seal/open`: `tw_aead_psa.c` on the board (PSA, mbedtls 4), `test/tw_aead_openssl.c` on a host | `cryptography` AESGCM |
| Vectors | `components/tw_codec/test/i1_vectors.txt` (a copy) | `vectors/i1_vectors.txt` (the original, generated by `tripwire/vectors.py`) |
| Tests | `components/tw_codec/test/test_vectors.c` + `Makefile` (ASan/UBSan) | `tests/test_codec.py` |

Firmware wiring: `main/lora_crypto.h` wraps `tw_seal`/`tw_open`; `main/lora_task.cpp`
holds the `tw_tx_t` state and the NVS boot; `main/gateway_task.cpp` runs the replay check
on (boot, counter) from the nonce.

**Roles.** Ours are variants of Batear's, so every existing `CONFIG_BATEAR_ROLE_*` check
still holds and upstream merges stay simple:

| Build | Kconfig | sdkconfig | What differs from Batear's role |
|---|---|---|---|
| `listener` | `BATEAR_ROLE_DETECTOR` + `TRIPWIRE_LISTENER` | `sdkconfig.listener` | nothing yet but the boot log; I2 and the sleep go here |
| `edge` | `BATEAR_ROLE_GATEWAY` + `TRIPWIRE_EDGE` | `sdkconfig.edge` | no `mqtt_task.cpp` (so no Wi-Fi start-up), RadioLib `transmit`/`startTransmit`/`finishTransmit`/`transmitDirect` poisoned in `gateway_task.cpp` |

- The poison is a **source-level** guard on our code. CI proves it bites: it appends a
  `transmit` call to the edge build and requires the compile to fail with "poisoned".
  RadioLib's TX code is still linked (its methods are virtual), so T17's SDR check is
  still the real proof that the edge emits nothing.
- Image sizes (firmware 310ff7b): edge 457 KB against the gateway's 1,103 KB, so Wi-Fi
  and MQTT really are out of the image; listener = detector, 498 KB.
- Not done yet for the edge (Phase 2): RS-485/I3, a replay table in flash. The config
  console still lists the gateway's Wi-Fi keys; they do nothing on the edge.

C API in one line each: `tw_tx_start(tx, sender_id, stored_boot)`,
`tw_tx_take(tx, &nonce, &persist_boot)`, `tw_seal`, `tw_open`,
`tw_relay(key, in, relay_nonce, hold_ds, rssi_dbm, out, alert_out)`,
`tw_replay_check` (1 accept, 0 reject, −1 table full).

### 2.4 The relay simulator

`tripwire-tools/tripwire/relaysim.py`, a discrete-event model of one alert flooding down
a line of listeners to an edge receiver (`EDGE = -1`, never transmits).

- **Radio:** SX1262, SF10, 125 kHz, CR 4/5, 22 dBm, 40-byte packet; Semtech sensitivity
  formula; half-duplex; 6 dB capture.
- **Listening:** duty-cycled, each listener checks the channel every `cycle_ms` (1 s
  default). The preamble is sized to one cycle plus one check (1.07 s), so airtime is
  **1.5 s** per packet. A 16-symbol preamble would be 0.60 s but is mostly missed.
- **Path loss:** log-distance with per-link shadowing and per-packet fading.

  | Preset | PL at d0 | Exponent | Fitted to |
  |---|---|---:|---|
  | `forest_dense` | 127 dB at 70 m | 5.8 | T9 literature (Iova, Ferreira, Callebaut) |
  | `forest_light` | 127 dB at 70 m | 2.7 | same |
  | `open` | 127 dB at 500 m | 3.3 | same |
  | `meshtasticator` | 127.41 dB at 40 m | 2.08 | Meshtasticator defaults, used by the tests |

- **Rules (`RelayRule.kind`):** `weighted` (ours, I2), `random` (old uniform 100–600 ms),
  `meshtastic` (the firmware's client rule). `cancel_after=k` cancels after k duplicates;
  left at `None` it is the kind's own (`dups_to_cancel`): **2 for `weighted`/`random`,
  1 for `meshtastic`**, so the Meshtastic checks still model Meshtastic.
- `test_weighted_wait_takes_longer_hops_than_random` pins `cancel_after=1`: at 2 the hop
  gap is noise (1.96 vs 2.00 over 1,500 trials), so it can only see the mechanism at 1.
- **Meshtastic's rule as modelled** (read from its firmware source 2026-10-19): CWmin 3,
  CWmax 8, `CW = map(snr, -20, 10, 3, 8)` in integer arithmetic (truncates, does not
  clamp), wait `(2·CWmax + random(0, 2^CW))` slots, slot = `max(2.25, 4 + 0.5)·Tsym + 7.6 ms`
  (44.464 ms at SF10/125), channel check before transmit, cancel on duplicate, hop limit 3.
- Results come from `Line.run` → `Trial` and `sweep` → `Summary`.

### 2.5 The hardware

One printed body, two uses. A **sun cap** with a solar panel makes a hand-placed road post; a
**fin cap** makes a dart. Four printed parts each, one screw, one zip tie, a nail for a point.
Source, parts list and build steps: `cad/onetube/`.

- **Boards:** Seeed XIAO **nRF52840 Sense** (mic and motion sensor on the board) plus
  Wio-SX1262 for XIAO, joined by 14 header pins. Our firmware still targets the ESP32-S3.
  🛑 The kit and the standalone radio board use different pins; check before porting.
- **Base receiver:** the same two boards on USB to a phone or laptop. No box to print.
- **Out of the first product:** tip dart, fiber spool and base box. None is drawn.
- **Site electronics differ:** the site pages still show a 4-mic array. One mic per unit, with every
  other unit set forward of the line, gives in or out from the order they hear the drone: right 97-98% of
  the time in `inout_sim.py`. A straight row is a coin toss.

### 2.6 Power and solar

Days on battery with no sun (`power_budget.py`, data sheet figures, 20% held back):

| Board and mode | mA | One 3,500 mAh cell | Two |
|---|---:|---:|---:|
| ESP32-S3, radio always on (today, slowed to 80 MHz) | 35.8 | 3 | 7 |
| ESP32-S3 slowed further, radio napping | 21.4 | 5 | 11 |
| **nRF52840, always listening, radio napping** | **3.8** | **31** | **62** |
| Same, if the board draws half as much again | 5.6 | 21 | 41 |
| nRF52840, 3 s on and 3 s off | 2.1 | 56 | 112 |

The processor share (36%) is counted, not guessed: see "The net on the $35 post's processor" in section 3. It was 20% until 2026-12-24.

The on-and-off row's cost in missed drones hasn't been scored, so don't plan on it.

Solar (`solar_sim.py`: NASA POWER hourly sun, temperature and snow, 11 winters, one cell, 3.8 mA):

| 100 mA panel | Pennsylvania | Eastern Ukraine |
|---|---|---|
| Tilted 60°, facing south, open sky | no dead days; lowest charge 79% | no dead days; lowest charge 27% |
| Same, half shaded | no dead days | 8 of 11 winters, up to 33 dead days |
| Same, half shaded, two cells | no dead days | no dead days |
| Same, three-quarters shaded or more | fails | fails |
| Lying flat | fails every winter | fails every winter |

- **Rule for a post: a tilted panel in the open, two cells and planned swaps under trees.**
- **Rule for a dart: two cells and four small upright panels, one on each side** (`fin_solar.py`), because nobody can aim a dropped dart. Eastern
  Ukraine, two cells: in the open 1 bad winter of 11 (6 dead days); half shaded 11 of 11 (up to 49), so plan one re-lay a winter. Pennsylvania: no dead
  days even half shaded. The dart uses 91 mAh a day; the panels bring in 56 (December) to 310 (June) in the open. **The panels aren't drawn, priced from a listing or fitted.**
- 🛑 **There is little to spare in Ukraine.** At 5.6 mA the open panel still holds in Pennsylvania, but Ukraine has 6 bad winters of 11, up to 15 days. Measure a real board before promising it.
- 🛑 **Never wire a bare panel to the XIAO's 5 V pin.** It also feeds the nRF52840's USB pin, rated for
  5.8 V, and "5 V" panels reach 6-8 V unloaded. Put a 5.1 V zener (1N4733A) across the panel and a
  Schottky diode (1N5819) in line.
- 🛑 **The charger can't sense a freezing cell** (its temperature input is tied off). Firmware has to
  hold it to 50 mA below 32 °F: P0.13 as an input is 50 mA, driven low is 100 mA. Whether driving it
  high stops charging is unproven; test it on a bench. Never charging below freezing costs Ukraine 3
  winters of 11.

## 3. Findings (model, not measurement)

From `tripwire-tools/reports/relay-sim-phase0.md` (400 trials per row). T9's field data
replaces these numbers when it exists.

- **Spacing for 90% delivery** from the far end of 20–30 listeners: dense forest ~100 m,
  light forest ~250 m, open ~1,200 m. A 20-listener dense-forest line is ~2 km.
- **Delay to the edge 15–40 s** at those spacings, ~2.3 s per hop. The listening cycle
  sets most of it: 0.25 s cycles cut the delay by ~40% at a battery cost T12 must measure.
- **Nearly every listener transmits once per alert** (17 of 20, 27 of 30, dense forest).
- **Hop cap 15 was too low** for 30 listeners in dense forest at 90 m: 62% vs 94% at 63.
- **The signal-weighted wait now leads random only slightly** (95% vs 92%, dense forest,
  80 m; 88% vs 54% under cancel-after-1). It still beats Meshtastic's client wait (78%,
  slower; 0.7–12 s waits at this slot time, tuned for chat).
- **Cancel-after-2 is the rule (Paul, 2026-10-19).** Cancel-on-one lost alerts: the
  front-most listener heard a copy from a listener *behind* it and cancelled, so nobody
  ahead was reached (15 of 20 failures traced). Two costs ~1.5× the transmissions for
  +7 to +19 points of delivery.

### The forward zone: nothing goes in by hand (Paul, 2026-12-24)

**Forward zone** means the strip on both sides of the front line where drones watch the ground and strike anything that moves, so people can't safely walk in.
Public reporting and the sources below call it the "kill zone". The site pages say forward zone too. It is the same place. A **dart** is our listening post with fins in place
of the solar panel, so a drone can drop it and it stands in the ground. It holds a mic, a radio, a battery and sometimes a fiber link. It listens and warns.

🔑 **The rule (Paul, 2026-12-24, reworded from his message):** the darts are great, and can use the same cheap fiber optics as the drones they protect troops from.
But outside the supply lanes, where troops can place things by hand, is the forward zone, one of the most dangerous places for troops to move. Placing darts by
hand there may be foolish, so model on that basis.

- **Supply lanes:** road posts with a solar cap, pushed in by hand. People already move there.
- **Forward zone:** darts only, laid from the air or by a ground robot. Nobody walks in to place, aim, repair or re-battery one, and nobody carries darts forward to a launch point.
- `tools/laymodel/forward_zone.py` models a mile of front on this basis, and the site pages follow it (2026-12-24).

**What public sources say** (read 2026-12-24). The pages are saved on Paul's PC in `tw-audio/step1/kz/src`; `kz/txt.py <page> <pattern>` prints the matching lines.
"Summary only" means a search summary, with the page itself not read.

| Question | What was found | Source |
|---|---|---|
| How deep is the forward zone? | 15.5 mi on both sides of the front line (May 2026) | Ukraine's drone forces commander, [Ukrainska Pravda](https://www.pravda.com.ua/eng/news/2026/05/14/8034645/) |
| | Crossed on foot for at least 9.3 mi on the most active sections; supply is hard out to 12.4 mi | A brigade commander, [RBC-Ukraine](https://newsukraine.rbc.ua/news/ukraine-s-frontline-kill-zone-expands-to-1786615823.html) |
| | 9.3–12.4 mi into Ukrainian-held ground, 6.2–18.6 mi on the Russian side. Convoys can't move safely within 3.1 mi of the front | [EPIK](https://epik.eu/publication/robots-take-risk/) |
| | Soldiers have walked as far as 15 mi to reach or leave a position | [War on the Rocks](https://warontherocks.com/ukraines-ground-robots-and-the-economics-of-survival/) |
| What already goes forward without people? | Ground robots: 31,398 checked supply and evacuation runs in October 2026, up from 7,511 in January. Up to 90% of supply in the best battalions. $8,000–20,000 each, 440–660 lb a load, up to 9 mph | [Project Leaflet](https://www.projectleaflet.com/post/ukraine-ground-drones-record), [EPIK](https://epik.eu/publication/robots-take-risk/) |
| | Heavy bomber drones bring almost all food, water and ammunition to some front positions. About 85% of their flights are supply | [War on the Rocks](https://warontherocks.com/ukraines-ground-robots-and-the-economics-of-survival/), [Novaya Gazeta Europe](https://novayagazeta.eu/en/articles/2026/11/18/the-tool-russia-hasnt-replicated-en) |
| | Engineers already lay from heavy drones: one brigade laid 3,000 mines in a week and put one exactly on a road from 262 ft up. Others said 131 ft was too high for that | [ArmyInform](https://armyinform.com.ua/en/2026/06/11/within-a-week-we-laid-3000-mines-and-drove-the-enemy-into-a-kill-zone-how-the-engineers-of-the-91st-support-brigade-turned-drones-into-a-tool-of-remote-warfare/) |
| What can the carrier lift? | Vampire: up to 33 lb over 12.4 mi, about $8,500. By weight alone that is 65–82 of our darts. A drone of that class hovers about 16 min fully loaded and cruises near 28 mph (the article's own sum) | [Defence Ukraine](https://www.defenceukraine.com/en/insights/russian-heavy-bomber-drones-2026/) |
| How long does a carrier last? | One unit lost 52 heavy bombers in 3,582 flights in a month, about 1 in 69 (summary only). Operators' estimates run 30–70 flights. So 1.4–3.3% lost a flight; the lay model's guess of 2% is inside that | [Ukraine Today](https://ukrainetoday.org/hidden-killers-inside-ukraines-combat-drone-statistics/) |
| | Russian spotters now watch the sky for them and send up interceptors | [Novaya Gazeta Europe](https://novayagazeta.eu/en/articles/2026/11/18/the-tool-russia-hasnt-replicated-en) |
| What does fiber cost? | Almost $30 a km, about $48 a mile, up from about $6 a mile in spring 2026. Fiber for one 19-mile drone: close to $1,000 | Financial Times, via [DroneXL](https://dronexl.co/2026/11/25/russia-outbuys-ukraine-chinese-drone-fiber-prices-sixfold/) |
| What does a spool weigh? | 6.2 mi: 2.2–3.1 lb. 12.4 mi: 3.5–4.4 lb (sellers' listings, summary only). Typical fiber is 0.25 mm thick | [Ukraine's Arms Monitor](https://www.ukrainesarmsmonitor.com/p/drone-warfare-in-ukraine-fiber-optic-9a4) |
| How far does fiber work? | Ukrainian fiber FPVs succeed 10–30% of the time out to 9.3 mi and up to 50% with 6.2 mi spools; Russian ones 80% out to 12.4 mi. That is the whole mission, not only the fiber | [Ukraine's Arms Monitor](https://www.ukrainesarmsmonitor.com/p/drone-warfare-in-ukraine-fiber-optic-9a4) |
| | A fiber-guided hexacopter bomber flew 6.2 mi through forest without losing its link (late 2024) | [Euromaidan Press](https://euromaidanpress.com/2024/12/05/ukraine-tests-fiber-optic-guided-hexacopter-bombers-to-counter-jamming/) |
| Does fiber lying on the ground last? | **Not found.** About 2,900 miles of spent fiber lie along each mile of front (an estimate). A vehicle or an animal crossing one can break it (summary only) | [Meduza](https://meduza.io/en/feature/2026/07/29/fiber-optic-cables-used-to-guide-drones-are-blanketing-ukraine-s-front-line-researchers-are-only-beginning-to-understand-their-environmental-impact) |
| How often is a supply robot lost? | **No published rate found.** One battalion says over half its evacuation runs succeed; one brigade reported losing 2–5 robots a day | [Ukrainska Pravda](https://www.pravda.com.ua/eng/news/2026/09/27/8055273/), [War on the Rocks](https://warontherocks.com/ukraines-ground-robots-and-the-economics-of-survival/) |
| How far back do heavy-drone crews launch? | **Not published.** NV gives a Vampire about 12.4 mi with 33 lb | [NV](https://english.nv.ua/russian-war/ukraine-outpaces-russia-in-bomber-drone-production-50586754.html) |
| Who else listens? | Zvook NW0 claims 490–1,480 ft with units 1,310–1,970 ft apart. Monava claims 1,640–3,280 ft. No air-dropped listener turned up | Summary only |

**What the model shows** (`forward_zone.py`, 200 runs, one mile of front for a year; every table is in `tools/laymodel/out/forward-zone.md`). Three darts a point with two
needed, 400 ft hearing, two 1.2 mi fibers to the position. This is stricter than the row drawn on the line-layout page, which has one dart a point and 656 ft hearing.

| Way | Dart | Flights | Darts | Drones lost | Cost | Walking in | At launch |
|---|---|---:|---:|---:|---:|---:|---:|
| Carried in, small quad | two cells and panels | 33 | 83 | 0.65 | $6,400 | 10 h | 2.7 h |
| **Up by robot, small quad (the plan)** | **two cells and panels** | **33** | **83** | **0.65** | **$8,900** | **0** | **2.7 h** |
| Up by robot, heavy drone | two cells and panels | 12 | 83 | 0.24 | $10,400 | 0 | 5.9 h |
| Up by robot, small quad | two cells | 78 | 239 | 1.5 | $20,100 | 0 | 6.5 h |
| Up by robot, small quad | one cell (as drawn) | 137 | 455 | 2.7 | $32,800 | 0 | 11.4 h |

- **What powers the dart matters more than what lays it.** Two cells and side panels cut the bill by nearly three-quarters.
- **The heavy drone can't launch from outside the zone.** With a mile of row aboard, at most 2.5 mi behind the front line in wind, 3.4 calm. It suits the first lay: 1 flight, not 10.
- **The fiber ends at the position.** To the rear it costs $62,700–130,800 a year and nothing in the model can fly it. Recommendation, **not yet agreed by Paul:** warn the people at
  the position first, and pass it back over the link they already have.
- **Hearing range decides the bill.** 656 ft: $6,100. 200 ft, where the scored recordings point: **$22,200**, 256 darts. Don't quote $8,900 without that.
- **If the other guesses are wrong:** 1% of darts lost a day, $13,800; 5% of fibers cut a day, $14,000; 70% upright, $10,700; one dart a point, $5,100.
- **High drops need a cloth on the tail** (`high_drop.py`). From 262 ft a bare dart lands at 77 mph and breaks. A 7 in disc holds it to 31 mph from any height, the same as a 33 ft
  drop; a 10 in disc holds 22 mph, which gets past frozen ground (1.3 times). Drift is about 60 ft from 262 ft in a 10 mph wind.
- 🛑 **Pure guesses:** 0.5% of darts lost a day, 1% of fibers cut a day, 2% of small quads lost a flight, 25% of robot cargo lost, 85% landing upright, half shade, and the panel's
  price, weight and fit. Exposure isn't zero until the quad can be reloaded under cover.

**Cutting that bill (Paul, 2026-12-24: 50-80% off, parts from Alibaba).** `forward_zone.py`, section "bulk parts"; every part and its source is in `bulk_parts.py`. **The site pages still show $8,900.**

| Step, each on top of the last | Cost a year | Cut |
|---|---:|---:|
| The plan above, a $49.50 dart | $8,900 | |
| Bulk parts, a $24.70 dart, a $340 drone, cheaper fiber ends | $5,100 | 43% |
| **Eight side panels, not four** (a $27.30 dart) | $4,400 | 51% |
| **Darts ride up on heavy supply drones, not robots** | **$3,400** | **62%** |
| One fiber a mile, not two (not recommended until we know how often one is cut) | $2,900 | 67% |

- At 200 ft of hearing the 62% row costs $7,800, not $22,200.
- 🛑 **These are asking prices for 1,000 darts, before shipping and duty. No seller has been contacted.** If they are all 30% too low, the 51% row is $5,300.
- **Fiber has no slack:** our $48 a mile is the going price. Some made-in-china pages still ask $2-4 a km, probably old prices.
- **Panels:** four on two cells run flat in half shade every winter of 11, eight in 1 of 11. One cell with eight is $4,000 but goes dark in 6 of 11. Eight aren't drawn, and may not fit.
- **Ruled out:** a single-use D cell ($5,200, more darts wear out); one-chip radio-and-processor modules such as Ra-08H (64 KB of memory, the detector alone takes about 62).
- **The supply-drone step** uses the published 1.4-3.3% lost a flight and counts no losses on the way to the drone's crew. At 10% lost a flight it is $4,700, no better than robots.
- **The $3.49 processor board is a clone.** Same chip name as the drawn board, but no mic or tilt sensor, and people report higher sleep current. Measure one before planning on it.

### The detector must be replaced

**Replaced on the XIAO build 2026-12-24 (next section).** Batear's own roles still use the rule. 🛑 **That rule doesn't hear FPVs.** `tools/sensormodel/real_audio.py` scored it on 48 minutes of
real 5 in and 7 in FPV recordings, mixed over outdoor backgrounds. Each row is the share of FPVs
caught in a 6 s pass, by how loud the drone is against the background:

| Detector | -5 dB | 0 dB | +5 dB | +10 dB | Other sounds that set it off | Outdoor false alarms an hour |
|---|---:|---:|---:|---:|---:|---:|
| Today's firmware | 0-3% | 1-6% | 1-15% | 0-19% | 6.8% | 3.9 |
| Harmonic comb alone | 0% | 0% | 0-2% | 0-3% | 1.8% | 0 |
| **Small net, strict** | 27-34% | 56-60% | 70-78% | 74-80% | 1.8-2.2% | 0-7.7 |
| Small net, loose | 38-54% | 63-72% | 78-84% | 78-87% | 3.6-5.7% | 0-34.8 |

- **Build the small net:** 67 numbers from one FFT stream, one hidden layer of 12, three averaged.
  Ranges are training on one FPV size and testing on the other.
- **Don't revive the harmonic comb.** It looked strong in synthetic noise and fails on real sound:
  sirens and alarm clocks score higher than drones.
- **The false-alarm column is weak:** only 16 minutes of plain outdoor sound. Days of it are needed.
- **What still fools it:** grass trimmers, chainsaws, hand saws, a toilet flush, snoring, crickets.
- Both rules that need no new parts are now scored (below): two posts within 10 s is a big gain, and ignoring a sound that stays is a small one.
- **Licences don't hold data back (Paul, 2026-12-24: "stop worrying about licensing").** Take the sound we need
  and write its licence down. For the record: ESC-50 and AeroSonicDB are marked non-commercial. `cnn41.py` trains on
  AeroSonicDB; `cnn40.py`'s "new" recipe trains on neither. The CC BY sets need a credit.
- 🔑 **Lay every sound, drone or not, over the same backgrounds.** Otherwise the net learns the
  background and the scores mean nothing. That happened here once.
- Hearing range (about 400 ft) and post spacing come from the older synthetic model and haven't been
  redone with these results.

### The trained net on the board

`tripwire-firmware` (since `6ade5c2`) runs the net on the XIAO ESP32S3 with an INMP441 mic. The flasher carries it since `e71e856`. 🛑 **Not yet run on a real board** (2026-12-24).

- **Where:** `components/tw_net` (plain C, one frequency row at a time, about 55 KB of RAM), called from `net_loop` in
  `main/audio_task.c`, behind `CONFIG_TRIPWIRE_NET` (on in `sdkconfig.detector_xiao` and `sdkconfig.listener`).
- **Same sums as PyTorch:** `make -C components/tw_net/test` compares 48 scores, worst gap 0.008. CI runs it (`net-host-test.yml`).
- **Which net:** `wide_none_0`, trained on every drone set except the fiber clips. Four seeds came out level on the same unheard hours
  (`common41.py`). Alarm line 3.45 gives about 0.2 false alarms an hour in unheard places, 1.76 about 1 an hour (`pick41.py`, 39 h).
- **To change the net:** train `cnn41.py <tw-audio> none 1200 <seed>`, pick a line with `pick41.py`, write the C with `export41.py`, run the host test, push.
- **Console over USB:** `line` shows or sets the alarm line (kept in flash), `audio on` streams the mic's sound for `bench.py`.
- **Wiring:** SCK D3, WS D4, SD D5, L/R D2 (held low; GND also works), VDD 3V3, GND GND.
- **The old firmware also skipped sound:** it slept 100 ms between 64 ms reads. `net_loop` never sleeps and logs anything lost.
- **Bench test:** `tools/weekend/bench.html` has the wiring and four sounds; `bench.py 120 bench` records the mic, checks it, and
  compares the board's scores with PyTorch's on the same sound. Needs `tw-audio/venv-torch` (it has pyserial).
- 🛑 **Room echo hides a drone from this net.** In simulation, a strong room echo took the close fiber pass from 100% of the time over the line to 3-79%, depending on background noise. A phone's
  weak bass alone did no harm. So bench-test with the speaker 6-12 in from the mic.
- **Echo in the training didn't clearly help, so the board keeps `wide_none_0`** (2026-12-24). `cnn42.py` blurs half of all sounds with echo;
  two nets, scored with `echo41.py`, `common41.py` and `pick41.py`. In the strongest echo, at 0.2 false alarms an hour, the close fiber clips
  went from 78% to 95% (seed 0) and 36% to 59% (seed 1). Against that, seed 1 lost the clean takeoff clip in places it never heard (100% to 0%),
  and with echo at 1 an hour, everyday sounds set both off about twice as often (15-17% to 32-36%). Two nets are too few to settle it.
  Wait for echo recorded on the real mic before trying again.
- **This mic and board have worked on a bench once.** On 2026-10-24 TheRobotCarlson ran an XIAO and INMP441 with the old tone rule, a Bluetooth
  speaker 12 ft away indoors: 139 s recorded with no gaps, and **no alarm in six Mini and 5-inch plays**. The raw recording is on their PC.
  They left it out on purpose, because the mic also picked up the room, so don't ask for it again. Their pull request is merged ("Recording outdoors" below).
- 🛑 **The logger's `mini` and `fpv` sounds score below the line even played cleanly** (at most 2.8). `fiber` is now its default.
- **RadioLib is pinned to 7.8** in `main/idf_component.yml`. The next major version doesn't compile with our HAL.
- **Cppcheck is red since 2026-12-24** on files we haven't changed: the checker got stricter. The builds don't depend on it.
- **Building on the PC:** `C:\Users\paulm\tw-audio\step1\build_xiao.ps1`, from PowerShell. Started from Git Bash, `idf.py` isn't found.
- 🛑 The reSpeaker 4-mic array on the PC belongs to star-trek-computer. Leave it alone.

### The net on the $35 post's processor (2026-12-24)

The post is drawn around an nRF52840 (64 MHz Cortex-M4). Cycles counted by running the compiled C in an emulator
(`tools/detector/cycles.py`), with the FFTs taken as 90,000 cycles each. **Never run on the chip.**

| Version | One score | Twice a second | Once a second |
|---|---:|---:|---:|
| Decimals, as shipped on the ESP32-S3 | 33.4 M cycles | 🛑 108% | 57% |
| **Whole numbers (int16)** | 19.6 M | 66% | **36%** |

- `components/tw_net/tw_net_int16.h`, picked by itself on a chip with the Arm DSP instructions. The ESP32 keeps the decimal version.
- Matches PyTorch: worst gap 0.011 over 48 scores. `export_int41.py` writes its weights; run it after `export41.py`.
- Once a second = build with `-DTW_NET_EVERY=32 -DTW_NET_SMOOTH=3`. It hears as well as twice a second (table below).
- The weights must sit in RAM (18.5 KB); from flash the chip waits on every read.
- **Newer board to watch: XIAO nRF54L15 Sense.** About the same price, mic on board, 128 MHz at 2.6 mA: about 18% at once a second.
  Not yet: a Seeed forum thread says the Wio-SX1262 doesn't work on it under Zephyr, and its first revision doesn't charge from the 5 V pin.

### Rules on top of the score (2026-12-24)

17 nets on places they never heard. Streams by `raw41.py` and `stream41.py`, rules by `rules41.py`, pairs by `pairs41.py`, table by `sumpairs41.py`.

| Scored once a second | Close fiber | Flying away | Probable fiber | Racers | Ten-inch |
|---|---:|---:|---:|---:|---:|
| One post, 0.2 false alarms an hour (~34 a week) | 98% | 45% | 48% | 43% | 22% |
| **Two posts within 10 s, 1 a week** | **99%** | **75%** | 63% | 60% | 38% |
| Same, if they hear it independently | 98% | 59% | 42% | 41% | 15% |

- 🔑 **Two posts agreeing is the biggest gain found so far.** The truth is between the last two rows.
- 🛑 **It assumes posts are fooled at different moments.** Pairs were made by laying recordings from one place side by side.
  Check on Amazon recorders that did run together: 0 joint alarms in 24 h at the weekly line, for five nets. Settle it with two real posts.
- **Each post alone would send about 0.6 maybes an hour** at that line, so the radio is a little busier.
- **Built:** the receiver logs and shows `CONFIRMED` (`main/pair_rule.h`, tested by `tests/test_pair_rule.py`), window
  `CONFIG_TRIPWIRE_PAIR_SECONDS`. On each post, `line pair` sets the lower line: 1.95 for `wide_none_0` twice a second. Once a second it is 1.74.
- **Ignoring a sound that stays** (`jump 180 0.9 2` in `rules41.py`): at 0.2 an hour, flying away 41% to 56% and 37% to 50%. No help at 1 an hour.
  Not built. Worth it only for a post on its own.

### Recording outdoors with our own mic (2026-12-24)

TheRobotCarlson's pull request 1 is merged. `sdkconfig.detector_xiao_wifi` sends the mic's sound and the net's score over Wi-Fi, so a board can sit outside on USB power
while a PC records. 🛑 **Our version has not run on a real board.** Theirs did, before we put the net in.

1. Build `build_xiao.ps1 detector_xiao_wifi`, erase the board, flash `merged_detector_xiao_wifi.bin`.
2. Put it on the house network: `python tools/provision_wifi.py --port COM7 --ssid NAME`. It asks for the password and prints the board's address and key.
   Or skip this and join the board's own network, `Tripwire-XXXX`, with the key as password.
3. Record: `python tools/wifi_listener.py ADDRESS --key KEY --output D:/somewhere`. 115 MB an hour; it stops with 5 GB of disk left. Keep the PC awake.
4. In the morning: `outdoor.py <that folder> --place backyard`. It lists every alarm with its time, pitch and a clip. Add `--keep` to save the night for training, only if no drone flew.

- Each board makes its own random key. Nobody gets sound without it. `show` over USB prints it.
- The mic hears people. Tell anyone nearby that it's recording.
- The recorder prints its free memory when a PC connects. Read that first on a real board: the net and Wi-Fi together are the tightest build we have.

### Data for fiber-optic FPVs

Main target (Paul, 2026-12-23): **fiber-optic FPVs**, mostly heavy 10-13 inch quads cruising near 37 mph.
The datasets, licences and links are on the site page `research/datasets.md`; this is what working with
them taught us.

- **Fiber test clips:** 16 s confirmed close and 6 s far off (DVIDS 994341), 9 s confirmed taking off and flying away
  over hills (994479, 140-149 s), 16 s probable (994481), and 11 s of three launches that are probably fiber (Kyiv
  Independent, `archive.org/details/youtube-BorF7i_QAFg`, at 872, 1061 and 1369 s). Cut by `prep6.py` and `cut_fiber2.py`. 🛑 **Never train on them**: they are the only fiber test we have.
- **Its hum is 325-340 Hz climbing and about 400 Hz passing close**, which fits the bench-data estimate
  for a 10-inch at 7.7-11 lb (295-430 Hz). So the net's 125-4,100 Hz band covers it.
- DVIDS clips that look useful and aren't: 995779 repeats 994341's flights under a voice-over, 994548 is
  silent while its drone is on screen, 1018367 is a fixed-wing Stalker, 1018168 from 223 s is an interview.
- 🛑 **A steady hum in an edited video is usually music.** The hums in DVIDS 984317 sit on the notes A and E, and four
  short military clips on archive.org have the same problem. A drone's hum slides as it winds up or passes.
  Check the spectrogram and the frames before keeping a clip.
- 🛑 **Labels in Zenodo 21935566 can't be taken at face value.** `Uav.zip` is an air base and sounds like
  large propeller aircraft, so it is trained as "not an FPV". `Electric.zip` has air-raid sirens inside
  stretches labelled drone; `prep5.py` cuts them out. Trained as labelled, the net would learn that a siren
  is a drone.
- **Fraunhofer distances:** the archive holds 82 min out to 768 ft. Its Zenodo page says about 106 min and
  1,411 ft. The difference is unexplained. Its raw level is only 3-13 counts, so `prep5.py` applies x50 gain
  before rounding.
- **Loudness:** 76.9 dBA low and 91.8 dBA high throttle for a 9.4-inch quad at about 3 ft, indoors
  (arXiv 2510.15383). Nothing found for a loaded 10-13 inch FPV.
- **Zvook's Ukrainian set** (arXiv 2608.14287) includes fiber FPVs and has no public download in the paper.
  Writing to the authors is Paul's call.
- **ESC-50 is replaced** by 7,177 FSD50K clips marked CC0 or CC BY (`fsd_pull.py`). Titles, authors and
  licences are in `tw-audio/npy5/fsd_credits.csv`. 🛑 A shipped net must credit the CC BY ones.

| Script (`tools/detector/`) | What it does |
|---|---|
| `prep5.py <tw-audio> fraun\|elec\|uav` | converts the three new sets into `npy4/` |
| `prep6.py <tw-audio>` | cuts the fiber test clips |
| `fsd_pull.py <tw-audio>` | fetches the FSD50K clips into `npy5/` |
| `passes37.py <sensormodel> <tw-audio>` | builds simulated passes at 37 and 60 mph |
| `cnn40.py <tw-audio> <held-out> [steps] [seed] [new\|old]` | trains and scores; "old" is `cnn30.py`'s recipe on the same tests |
| `compare40.py <tw-audio>` | puts all the results side by side |
| `paired40.py <tw-audio>` | new minus old, pair by pair, with the scatter |
| `both40.py` | the same over both rounds; the source of the first results table below |
| `pull_out.py pull <places>` | outdoor hours from seven places and the DJI Flip set into `npy6/`, by HTTP range (no 100 GB zips) |
| `prep7.py city\|adelaide\|aero` | New York streets, Adelaide and the aircraft clips into `npy6/` |
| `cut_field.py` | cuts the racing-FPV and Mavic test clips (never trained on) |
| `cnn41.py <tw-audio> <held-out> [steps] [seed]` | **the current recipe**: `cnn40.py` new + nine places, practice on its own false alarms, a fixed siren share |
| `runall41.sh`, `rundist.sh` | the ten runs, and the extra distance runs; one at a time, each peaks at 10.6 GB |
| `fair41.py pairs 40 [set]` then `sum41.py` | **the fair comparison**: every recipe on the same unheard hours at the same false-alarm rate |
| `dist41.py` | the same for the measured-distance flights |
| `pick41.py`, `common41.py` | choosing the net and alarm line for the board |
| `cnn42.py`, `echo41.py` | training with echo added, and how much echo hurts a net |
| `export41.py` | writes the net as C, plus the test sound |
| `bench.py` | records and checks a real board's mic over USB |
| `culprits.py`, `culpic.py` | which recordings cause the false alarms, and their spectrograms |

### Results: outdoor sound from nine new places (2026-12-24, current)

Ten runs of `cnn41.py`, each tested on two places it never heard plus New York days it never trained on, against the
`cnn40.py` nets on the same recordings. Reports: `runs/2026-12-24/places-siren-fix` (current), `places-first`, `distance`.

| | `cnn41` | `cnn40` new | `cnn40` old | Bigger than the scatter? |
|---|---:|---:|---:|---|
| New places, alarms an hour, own strict line | 0.43 | 1.27 | 3.21 | against old, yes; lower in 7 of 10 against new |
| The same, repeats within a minute counted once | 0.16 | 0.38 | 0.84 | as above |
| Sirens, alarms in 23 min, own strict line | 0.1 | 1.1 | 3.4 | yes |
| At 1 alarm an hour: confirmed fiber close | 100% | 87% | 78% | yes |
| ... confirmed fiber flying away | 67% | 34% | 13% | yes |
| ... probable fiber | 60% | 45% | 39% | weak |
| ... ten-inch (4 pairs) | 32% | 19% | 17% | yes, small sample |
| At 0.2 an hour: fiber close / flying away / ten-inch | 66 / 7 / 4% | 50 / 0 / 4% | 50 / 0 / 3% | close only |
| Camera drones at 300-500 ft, 1 an hour (4 pairs) | 9% | 20% | - | worse in 3 of 4; one pair is most of it |

- **Use `cnn41.py` from here on.** Fewer false alarms in new places and better on fiber FPVs at the same rate.
- 🛑 **It is probably worse on faint, distant camera drones.** Not explained. A guess to test: practising on its own false
  alarms teaches it to distrust faint steady hums. Try it with the practice step off, and score with `dist41.py`.
- 🛑 **Still about 27 alarms a week in a new place** (0.16 an hour, repeats merged). The goal is 1.
- 🔑 **Compare recipes at the same false-alarm rate (`fair41.py`), never each at its own line.** Lines land in different places,
  and it changes the answer: the distance loss and the siren cost only showed up that way.
- 🔑 **Use every held-out hour.** A 2-hour sample let one 5-minute recording (`westcoast__Site_310_Rep_B`) decide the result.
- 🛑 **New background sound dilutes the old.** Sirens fell from 3.5% to 1.5% of the background practice and siren alarms went from
  1.5 to 7. `cnn41.py` now gives them a fixed 7%. That cost hearing on the probable fiber clips (79% to 60% at 1 an hour; 43% to
  16% at 0.2), so the share is a dial, not a free win.
- **What sets it off now:** a hum at about 240-400 Hz lasting minutes, which looks like insects at the microphone (west coast, Hawaii, New
  England), and a machine at multiples of 60 Hz (coffee farm). Read off spectrograms, not confirmed by ear.
  Muting a long hum was tried and helps little; two posts agreeing helps a lot ("Rules on top of the score"). Merging repeats already removes about 60% of the alarms.
- **More fiber sound:** public video is nearly used up (DVIDS and archive.org searched). A long hum that sits on one pitch is music; one
  that slides is a drone. The Zvook project is the best source left, and writing to them is Paul's call.

### Results: the fiber-focused retrain (2026-12-24, superseded by the section above)

Two rounds of 19 full runs of `cnn40.py`: six held-out groups with both recipes, the ten-inch group again on three
more day splits, and Fraunhofer with the new recipe only. Reports are in `tools/detector/runs/2026-12-24/`. Strict
line, nine matched pairs, average of both rounds with each round in brackets:

| | New | Old | Bigger than the scatter? |
|---|---:|---:|---|
| Confirmed fiber clips close in, share of time flagged | 83% (87, 78) | 83% (89, 76) | no |
| Fiber clip far off, runs that noticed it | 1 of 18 | 1 of 18 | no |
| Simulated fiber passes at 37 mph, all distances and leads | 66% | 65% | no |
| Ten-inch at 98 ft, share of time (4 pairs) | 11% | 9% | no |
| Outdoor false alarms a week, 30 different hours | 20 (26, 14) | 39 (17, 62) | no |
| Roadside with sirens, alarms in 23 min | 1.6 | 8.0 | yes |
| Air base with no plane, alarms | 4 | 16 | yes |
| Everyday sounds, open set | 2.3% | 3.5% | yes, small |

- **At the time: use the new recipe.** (`cnn41.py` has replaced it.) It loses nothing we can measure on fiber clips and is fooled less by sirens and
  machinery. It isn't a better fiber detector, so don't describe it as one.
- 🛑 **False alarms are what blocks shipping, not the drone data.** Both recipes are far over the goal of 1 a week.
  Outdoor hours from more places helped (section above) but did not fix it.
- 🛑 **Don't compare recipes on one round of outdoor false alarms.** Between rounds the winner flipped. The strict line is
  the single loudest moment of about 7 hours, so it jumps from run to run.
- 🛑 **The name filter `wind_1` also catches a drone:** `volanti__two_propellers_with_wind_14m...`. Round 1 trained on it as
  background in both recipes. `cnn40.py` now skips every `volanti__` file; `cnn30.py`, `fpv_check.py`, `range_check.py`
  and `range_sim.py` still have the old filter.
- 🔑 **One run proves nothing.** On the same ten-inch recordings (98 ft) the new recipe flagged 7% to 18% of the
  time depending only on which days it trained on. Compare recipes over several seeds with `paired40.py`.
- **The loose line is where the new recipe gains:** ten-inch at 98 ft flagged 40% of the time against 26%, in all eight pairs.
  It costs 6.9 false alarms an hour (old 5.5), so it is only usable if a second sensor has to agree.
- **The siren gain may not travel.** Its test recordings are separate, but come from the same roadside project
  as the ones it trained on.
- **The simulated fiber passes look too good beside the ten-inch ones** (95% against 30% at 300 ft, 40 dB lead).
  They rest on two short clips from a camera with automatic gain. Don't quote them as range.
- **Measured distance (Fraunhofer Phantom 4, held out):** flagged 45-54% of seconds inside 200 ft, 25% at
  200-300 ft, 15% at 300-500 ft and none past 500 ft (only 94 s there).
- **Duplicates:** the air-base set was searched for repeats. The one real copy is dropped in `cnn40.py`.

## 4. How to run and debug

### Reading a Saturday test's results (from any session, phone included)

The logger saves each session online as it goes, so nothing gets exported. No credential is needed:

```bash
curl -s https://tripwire-sessions.paulmichaelrenzi.workers.dev/sessions          # every session, newest first
curl -s https://tripwire-sessions.paulmichaelrenzi.workers.dev/sessions/latest   # the newest, in full
```

A session is `{session, gateway, saved_at, runs, events, raw}`. Each run already carries its summary (`heard`, `first_alarm_s`, `packets`, `rssi_median`, and so on), and speaker runs carry `level_dba`, `gain_db` and `cal_dba`. The pass mark is heard at 100 m emulated; under 60 m is a fail. The Worker is `worker/` (KV namespace `tripwire-sessions`, deploy with `CLOUDFLARE_WORKER_DEPLOY_TOKEN`). Reads and writes are open, so it holds test data only.

### Python (on the PC)

```bash
cd /c/Users/paulm/tripwire-tools
pip install -r requirements.txt
python -m unittest discover -s tests          # 17 tests: codec vectors + simulator
python -m tripwire.relay_report --trials 400 > reports/relay-sim-phase0.md
```

### CAD and sensor models (on the PC)

```bash
cd /c/Users/paulm/tripwire/cad/onetube
PY=/c/Users/paulm/.venvs/cad/Scripts/python.exe      # has CadQuery; the system Python doesn't
$PY -B build.py                                      # writes out/ and out/sheet.json (weights)
$PY -B check_dart.py post                            # also: dart, prints; and check_rack.py, check_drone.py
cd ../../tools/sensormodel
python power_budget.py ; python solar_sim.py         # solar downloads NASA data once, then caches it
python -I -B real_audio.py C:/Users/paulm/tw-audio/npy fpv5    # and fpv7; about 75 s each
```

- All 97 fit checks passed 2026-12-23. Run the check scripts side by side; they're independent.
- `dart_sizing.py` reads weights from `sheet.json`, so run `build.py` first.
- The recordings are in `C:\Users\paulm\tw-audio`, on Paul's PC only. The script's header names the sets.
- **The lay models** (`tools/laymodel`, `tools/routemodel`) were fixed 2026-12-24: each sortie is charged only for the darts it carries, darts lost with a drone count, and the dart's weight comes
  from `cad/onetube/out/sheet.json`. A lay is about 23 darts and 8 sorties. Flight counts quoted before that are wrong.
- Run them with `py -B forward_zone.py` (1 min), `lay_model.py`, `fibre_cases.py` (6 min) and `route_model.py`. `fin_solar.py` and `high_drop.py` are in `tools/sensormodel`; `fin_solar.py` needs numpy.
- The laying video on the line-layout page predates the fix. `assets/data/lay-demo.json` is its data, so leave the two as a pair.

### C codec tests

🛑 **There is no C compiler on Paul's PC.** Run them in one of two places:

- GitHub CI: workflow `codec-host-test.yml` (installs `libssl-dev`, runs
  `make -C components/tw_codec/test`). ESP-IDF builds of all five roles (Batear's three
  plus `listener` and `edge`) run in `esp-idf-build.yml`.
- 🛑 `gh` in `tripwire-firmware` resolves to **Batear** (the `upstream` remote) by default.
  Always pass `-R paulrenzi/tripwire-firmware`.
- `ssh ubuntu@claude-dev` (gcc 11 + libssl-dev): clone or copy the repo there, then
  `make -C components/tw_codec/test`. 102 checks pass under ASan/UBSan.

### Changing the packet or the vectors

1. Change `tripwire/codec.py` **and** `components/tw_codec/tw_codec.c` together.
2. Regenerate: `python -m tripwire.vectors > vectors/i1_vectors.txt` (never edit by hand).
3. Copy the file to `tripwire-firmware/components/tw_codec/test/i1_vectors.txt`.
4. Python tests fail if the committed file differs from the generator, or if the two
   copies differ (when the firmware repo sits beside the tools repo).
5. `.gitattributes` keeps `*.txt` LF on every checkout; a CRLF copy would break the
   byte-identical check.

The vector file covers: seal (first boot, reboot, other listener same counter, last
counter in a boot, wrap to the next boot, other key), relay (hop 1, hop 2, saturation),
open_fail (tampering), tx (the nonce state machine) and replay. The test also asserts no
(key, IV) pair repeats anywhere in it.

**Prove a test can fail before trusting it:** mutating one vector byte fails both the C
(4 checks) and Python tests; that was checked 2026-10-19.

### Debugging the simulator

- Each simple case in `tests/test_relaysim.py` pins the path loss with `link_db` (no
  shadowing, no fading) so the expected answer is exact. Copy that pattern to isolate a
  behaviour.
- To see why an alert died, run one `Line.run(rng, origin)` and read `Trial.senders`
  (who transmitted, in order) and `Trial.reached`.
- A statistical test compares against an exact probability within 4 standard deviations.
  If one fails, first suspect the "exact" formula: the cluster test once failed because
  the formula ignored two nodes tying on a slot (they collide, nobody decodes, more relay).

## 5. Gotchas

- 🛑 Never write a backslash through a bash heredoc (a `\\n` in a Python heredoc
  silently changed meaning). Use the Write/Edit tools.
- The research repo's default branch is **main**, not master.
- The research site is public: never put keys, the private repo contents beyond what the
  spec already says, or anything Paul marks private on a published page.
- Verify a published page by rendering it with `?cb=<sha>`, never by an HTTP 200.
- Meshtasticator's README now says **CC BY 4.0** (the plan still records it as
  unlicensed).

## 6. Status and open items (as of 2026-12-24)

**Done**
- Packet, codec, relay simulator, `listener` and `edge` roles building in CI (Phase 0).
- **First run on a board, 2026-10-24:** a XIAO ESP32-S3 indoors, a speaker 12 ft away. It raised 0 alarms
  in 6 drone playbacks and 0 in 8 background runs. It was awake throughout (2,169 mic-level messages). The
  link was Wi-Fi, so **the radio is still untested**.
- Printed road post and dart drawn, and battery, solar and detector scored in models.
- Small spectrogram net trained on public recordings (`tools/detector/cnn30.py`, results in
  `tools/detector/runs/`). On drones and days it never heard: a ten-inch FPV noticed in 12 of 13
  recordings, and 3 false alarms in 30 outdoor hours (about 17 a week per post; the goal is under 1).
  The recordings are on Paul's PC, outside git; `_handoff/2026-12-23-detector-data-fiber-focus.md`
  lists them and what to do next.
- Retrained for fiber-optic FPVs on openly licensed sound, two rounds of 19 runs (`tools/detector/cnn40.py`). Level
  with the older recipe on fiber clips, far fewer siren alarms, and still about 20 outdoor false alarms a week. Results
  are in section 3.

- Retrained with 110 outdoor hours from nine new places (`cnn41.py`, ten runs): false alarms in unheard places down from 1.27 to
  0.43 an hour, and fiber FPVs heard better at the same rate. Still about 27 alarms a week, and probably weaker past 200 ft.
- **Fiber cutter lead checked:** DVIDS 998638 (1st Cavalry, Fort Hood, Feb 27, 2026) is a small quad with a scissor-type cutter on its
  nose, flown near another drone in a hangar. The frames checked don't show it cutting a line. It needs a pilot; our strap doesn't.

**Nothing from the new design has been printed, dropped, flown or left outside.**

**Main target (Paul, 2026-12-23): fiber-optic FPVs.** They are mostly heavy 10–13 inch quads cruising
near 37 mph. Model and test on those first. What we hold of one in flight, and how to use it, is in section 3.

- Two-post rule, a detector small enough for the $35 post, and the Wi-Fi recorder (2026-12-24, section 3). None has run on a real board.

- **Forward zone (Paul, 2026-12-24): nothing goes in by hand.** Modeled, and on the line layout, road guard, cost and field-conditions pages (section 3).


**Open, in this order**
1. **Draw the forward-zone dart:** two cells, eight side panels if they fit (four if not), and a cloth disc on the tail for high drops. Then price a real panel. The yearly bill rests on it.
2. **Bench test the mic and board** (Paul, `tools/weekend/bench.html`; **waits until Paul says the board is wired**), then record a week of ordinary outdoor sound with the Wi-Fi recorder.
   Nothing the detector has heard was recorded with our mic, so this is the biggest unknown and costs nothing new.
3. **Two boards side by side for that week.** It settles whether posts are fooled together, which the two-post result rests on.
4. **Firmware for the nRF52840:** mic, radio, sleep and charging around `tw_net` and `tw_codec`. Then measure its real current. The battery table rests on data sheets.
   Send a "can't hear" flag in the heartbeat when wind, rain or a blocked mic drowns everything. The packet already has the level.
5. Print one road post and leave it outside through the winter: panel, rain, frost, printed windscreen
   against foam, and radio range with the antenna behind the panel.
6. Test the charger's cold setting on a bench.
7. Drop-test one dart. The model says frozen ground or gravel would break it (0.8 times the strength
   needed; 2.5 in hard soil, 8.4 in soft; with two cells 0.6, 1.9 and 6.4).
8. Redo the package and parts prices on `costs.md`, and the 3D model page, for the new design. The yearly costs are done. The overview and the design page are done (2026-12-24).
9. Ask an export lawyer before anything goes abroad.
10. **Test a second mic in each post for wind.** Wind noise differs between two mics 9-12 in apart and a drone's sound doesn't. A few dollars, and the board
   can take two. Only worth it if the week outdoors shows wind drowning the drone.
11. Record a real FPV outdoors with this mic in this body, a ten-inch if anyone has one.
12. Optional: run Meshtasticator on the relay simulator's simple cases as an independent check.
