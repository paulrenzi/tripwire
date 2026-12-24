# Handoff: detector data hunt, fiber-optic FPVs first, then the fiber cutter

Written 2026-12-23, about 11:15pm ET, at tripwire HEAD `51a3d23` (this handoff is the next
commit). It replaces no earlier handoff. The playbook (`docs/PLAYBOOK-DRONE-DETECTION.md`) is
still the authority, and this file is history.

**What this work is:** a passive listener that warns people a drone is coming. Everything here
is public datasets and public-domain video, used to train and test that listener.

## Paul's direction (his words, 2026-12-23)
- "Grab all the data that will give us the best result, whatever it takes. After we handle
  this, we move onto the fiber optic wire cutter to increase effectiveness and reduce
  complexity and cost."
- "Remember, the main target is fiber optic drones. They have tech for everything else"

## Where things stand
- **Nothing was retrained this session.** The session found and downloaded more data, then
  stopped for this handoff. The last trained results are below and in `tools/detector/runs/`.
- **The data is not in git.** It is on Paul's PC in `C:/Users/paulm/tw-audio` (about 20 GB). All
  of it can be downloaded again with the scripts in `tools/detector/`.
- The scripts in `tools/detector/` are copies of the ones in `tw-audio`. Several still have that
  folder's path written into them.
- `_scratch_ui/` is untracked and never committed.

## Downloaded this session (complete; sizes match Zenodo)
| File in `tw-audio` | Source | Licence | State |
|---|---|---|---|
| `new/field2/Uav.zip` (786 MB) | Zenodo 21935566, general multirotor campaign | CC BY 4.0 | not opened |
| `new/field2/Electric.zip` (1,237 MB) | Zenodo 21935566, electric-UAV campaign | CC BY 4.0 | not opened |
| `new/fraun_full/MicArrayData30s.zip` (1,515 MB) | Zenodo 17525811, Fraunhofer: 8 flights, about 106 min, DJI Phantom, Mavic and Align, 8 mics, GPS distance for every 30 s (most within 656 ft, farthest 1,411 ft) | CC BY 4.0 | not opened |
| `new/dvids/<id>.wav`, `.json`, `.jpg` | Sound tracks of 14 US military videos from DVIDS | public domain (each page says so) | 3 of 14 checked against the picture |
| `hunt/fpvdb/db.zip` | Zenodo 24958054, FPV-DB motor bench tables | CC BY 4.0 | used below |

The Fraunhofer set is a second set with measured distances, beside Lund. Unlike Lund, its
licence lets us train on it.

### The DVIDS clips: the only fiber-optic FPV sound found so far
Only the sound was kept (16 kHz mono); the video files were deleted. Each `.json` holds the
title, description and source address. Spectrograms are in `tw-audio/pics/fiber1.png`,
`fiber2.png` and `fiber3.png`.

| ID | What the page says | What was checked |
|---|---|---|
| 994341 | Fiber-optic FPV over-water demo, Camp Pendleton, Jan 27, 2026 | **Frames at 164–172 s show a fiber FPV with its spool flying close.** Strong drone lines at 158–171 s, shorter ones near 128–135 s |
| 994481 | Same event, live-fire rehearsals, Jan 28 | Strong drone lines at about 100–115 s, bursts at 75–95 s. Frames not checked |
| 994548 | Same event, Jan 27–29 | No clear drone lines. Two silent gaps |
| 995779 | Same event, edited 2:14 piece | Lines at 20–28 s and later. Frame sheet made (`995779_0.jpg`), not looked at |
| 1018367 | "Fiber-optic FPV live fire", Camp Lejeune, July 9, 2026 | **Frames at 136–274 s show a fixed-wing VXE30 Stalker, not an FPV.** The strong lines at 180–270 s are the Stalker. Don't label them fiber FPV. First 136 s not checked |
| 1018168 | Neros Archer FPVs, South Korea, Aug 5, 2026 (549 s) | Drone-like lines through 220–549 s. Not labelled |
| 1006648 | Marine attack drone team, slow motion | **Sound track is silent** |
| 977793, 1000570, 962882, 984904, 1027843, 1006131, 985409 | Ordinary FPV training | Not labelled |

- **Verified fiber-optic FPV flight sound so far: well under a minute.**
- These are edited clips from a camera mic at an unknown distance, with automatic gain, talking
  and wind. Use them as a held-out test of "does the net notice a real fiber FPV". Don't use
  them for loudness or range, and don't train on them while they are the only fiber test.
- DVIDS forbids robots on `/search/` and `/download/`. The session fetched only single
  `/video/<id>` pages found by web search, and the mp4 each page embeds.

## Found but not downloaded
| Source | What | Licence | Note |
|---|---|---|---|
| Zenodo 23613504 | 7.2 h of a hovering DJI Flip on 16 mics, plus 28 field backgrounds and 45 re-recorded other sounds | CC BY 4.0 | 20.4 GB. Camera drone, low priority |
| Zenodo 19671580 | DJI Mini 2 recordings | CC BY 4.0 | 5.5 GB, low priority |
| Zenodo 23170386 | Indoor DJI Flip, Neo 2, Mini 4 Pro, Matrice 350 | CC0 | Indoor, low priority |
| Zenodo 15391924 | UaVirBASE, drone sound from many positions | CC BY 4.0 | 13.8 GB. Drone type not checked |
| Zenodo 22980617 | "ITU ARIS Lab. Acoustic Drone Dataset" v1.1.0 | CC BY 4.0 | Looks like a repackaging of the ITU set we have (22682339), with split lists. Check before using both |
| Hugging Face `geronimobasso/drone-audio-detection-samples` | 27 h drone, 34 h other | marked MIT | **Don't train a product on it.** It is built from other sets, some non-commercial (Al-Emadi, ESC-50) |
| Hugging Face `ahlab-drone-project/DroneAudioSet` | 23.5 h, mics on or near the drone | MIT | A search summary says its paper (arXiv 2510.15383) gives 91.8 and 88.3 dBA at high throttle. **Not verified, distance unknown.** Read it: full-throttle loudness is our missing number |
| arXiv 2608.14287 | Battlefield set, 300,000+ nine-second clips. Its small-drone class, which includes fiber FPVs, has 441 clips | unknown | **Best lead for real battlefield sound.** Known only from a search summary. Read it and ask the authors |
| samit.khpi.edu.ua article 382541 | 271 Shahed-type recordings (65 min), 43 missile recordings (15 min) | unknown | Search summary only |
| Zenodo 4060432 (FSD50K), 6392324 (SONYC-FSD-SED), 6413788 (USM), 13893977 (gunshots, Vietnam) | Other sounds | per clip CC0 or CC BY; CC BY; MIT; CC BY | **To replace ESC-50**, which is non-commercial. Filter FSD50K by clip licence |
| Zenodo 20038954, 7078499 | More annotated outdoor soundscapes | CC BY 4.0 | More false-alarm hours |
| Zenodo 10215080, 12775560 (AeroSonicDB) | Low-flying aircraft | non-commercial | Test only |
| Zenodo 10701274 | Forest soundscapes dominated by aircraft | CC BY-SA 4.0 | Share-alike. Decide before training on it |

- Not usable yet: the Wikimedia Commons search (`hunt/commons.py`) returned "search too busy"
  or nothing. Try again.
- A press report (TASS) says a Russian acoustic detector hears a light FPV 164 ft up from about
  460 ft hovering and 820 ft moving, in wind up to 11 mph, and 50–100% farther for a loaded
  FPV. It is a maker's claim, not a test.

## What a fiber-optic FPV is, from makers' pages (read 2026-12-23)
- **BlueBird Zhakh 10:** cruises at 37 mph, tops out at 56 mph, flies 25 min, carries 2.2 lb,
  6S4P pack, reach 12.4 mi. 13- and 15-inch versions exist.
- **GRIM TECH:** 8-inch with a 6.2 mi spool, 10-inch with 6.2–15.5 mi, 13-inch with 15.5–18.6 mi.
- **AeroFox fiber editions:** 10-inch with 3115 900KV motors and 10×5 three-blade props, 2.1 lb
  bare plus a 2.6 lb pack. 13-inch with 4312 508KV and 13×10 props, 3.3 lb bare plus a 4.6 lb
  pack. 15-inch with 4315 360KV and 15×7 props.
- **So the target is a heavy 10–13 inch quad cruising near 37 mph.** `passes.py` and
  `range_sim.py` still fly a pass at 60 mph, and most of our FPV recordings are 4–7 inch.

## Estimated hum pitch (a model from bench data, hover only)
From FPV-DB bench rows: thrust fitted to rpm squared for each prop, each motor lifting a quarter
of the weight, three blades.

| Props | 7.7 lb | 11 lb | 15.4 lb |
|---|---|---|---|
| 8-inch | 445–540 Hz | 530–640 Hz | 630–760 Hz |
| 10-inch | 295–360 Hz | 355–430 Hz | 420–510 Hz |
| 11-inch | 270–295 Hz | 320–355 Hz | 380–420 Hz |
| 13×8 | 223 Hz | 267 Hz | 316 Hz |

- A 7-inch at 4.4 lb comes out at 505–530 Hz.
- Forward flight needs more thrust than hover, so real pitch will be somewhat higher.
- The net listens from 125 to 4,100 Hz, so these fall inside it.
- **Not checked against any recording.** Check it on the February 10 ten-inch recordings and on
  clip 994341.

## Ideas to test (not results)
1. A pass at 37 mph instead of 60 gives a post about 60% longer to hear it.
2. Bigger props and more weight probably mean a louder, lower hum, which carries farther.
   Nobody has measured it.
3. The closest real sound we hold is the ten-inch FPV in Zenodo 21935566 (February 10).

## Last trained results (before this session's downloads)
`cnn30.py`, 1,200 steps, strict alarm line, everything tested was held out. Files:
`tools/detector/runs/x_*.txt`.

| Test | Result |
|---|---|
| Ten-inch FPV, low | noticed in 7 of 7 recordings |
| Ten-inch FPV, 98 ft up | noticed in 5 of 6 |
| Ten-inch FPV, share of 10 s stretches noticed | 60% (DJI mic), 30% (iPhone) |
| ITU flights | noticed in 19–28 of 35 |
| Simulated 60 mph pass, 100 ft up, loud drone on a quiet day, overhead / 300 ft / 500 ft to the side | Batear 4-inch 73/57/43%, Batear 5-inch 42/17/8%, DJI FPV 78/72/44%, Saarmets 5-inch 33/4/0% |
| Lund flights with measured distance | almost nothing flagged past 500 ft |
| False alarms | 3 in 30 outdoor hours on days never trained on, about 17 a week per post. Goal: under 1 |

- Size: 8,633 weights, 3.91 million multiplies per 2 s window, largest layer 93 KB. Estimated
  to fit the nRF52840. Never run on one.
- A cruising DJI FPV measures about 73 dBA at 3 ft (Salford). Full-throttle loudness of a
  7–13 inch FPV is still unknown.
- ESC-50, used in training, is non-commercial. Replace it before selling.

## How to run
- Training: `C:/Users/paulm/tw-audio/venv-torch/Scripts/python.exe -I -B cnn30.py C:/Users/paulm/tw-audio <held-out> [steps] [seed 0-3] [width]`.
  Held-out sets are listed in `HOLD` in the script. Seeds 0–3 test each outdoor day once.
- One run takes 90–125 s at 1,200 steps on the RTX 4080 SUPER. Two at a time is safe.
- Everything else: `C:/Users/paulm/.venvs/cad/Scripts/python.exe -I -B`.
- Downloads are untrusted: each in its own folder, read with `-I`.
- `hunt/`: `zen.py` (search Zenodo), `rec.py` (read a Zenodo record), `dvids.py` (sound from a
  DVIDS video page), `frames.py` (frames between two times), `look.py` (spectrograms),
  `page.py` (text of a web page), `get.sh` (download with resume).
- `prep.py` to `prep4.py` turn each source into 16 kHz `.npy`; `passes.py` builds the simulated
  passes; `what_fired.py` shows what set off a false alarm.

## Next steps, in order
1. Open `Uav.zip`, `Electric.zip` and the Fraunhofer zip, each in its own folder. Convert them the
   way `prep4.py` does, keeping Fraunhofer's distances.
2. Label the DVIDS clips against their frames (`hunt/frames.py`). Cut the fiber-FPV flight parts
   into a held-out "fiber" test.
3. Change the simulated pass to a 10–13 inch drone at 37 mph and run it again.
4. Retrain with the new recordings, 7–13 inch weighted up, ESC-50 replaced by openly licensed
   clips, and more planes and engines. Report false alarms on days never trained on.
5. Read arXiv 2608.14287 and 2510.15383.
6. Add the datasets and results to `research/datasets.md` and playbook section 3.
7. **Then the fiber cutter.** Start from `_handoff/2026-10-23-fibre-cutter-research.md`,
   `countermeasures/fiber-cutter.md`, `tools/cuttermodel/cutter_model.py` and `cad/bandcutter/`.
   One new lead: DVIDS video 998638 (Feb 27, 2026), a 1st Cavalry Division lab drone said to cut
   fiber with a "Picatinny Cutting System". Known only from a search summary.

## Still waiting on Paul from earlier
- A ten-inch FPV clip in the Saturday test (`weekend-test.md` plays only a Mini 4 Pro and a 5-inch).
- Starting the nRF52840 firmware with a sound recorder.
- Updating the site's build and cost pages to the new design.

## Carried forward
- `tools/laymodel/lay_model.py` still charges every flight for a full load of darts. Don't quote
  its flight counts.
- The harmonic "comb" detector failed on real sound and was dropped.
- Earlier catch rates that left out 17 Batear FPV clips were too high. The table above includes them.
- A teammate's phone clip of large RC planes is in `tw-audio/lums-pond-2026-11-11/`. It is not
  FPV range evidence and stays off the public repo.
- Site pages and the logger use US units only. Times are US Eastern.
