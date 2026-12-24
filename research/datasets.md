---
title: Training data and sound libraries
parent: Research Notes
nav_order: 5
---

# Training data and sound libraries
{: .no_toc }

1. TOC
{:toc}

## Public datasets found

| Dataset | Contents | Licence / access | Use |
|---|---|---|---|
| **DroneAudioset** | 23.5 h annotated recordings, wide SNR range (down to −57 dB) | MIT; Hugging Face `ahlab-drone-project/DroneAudioSet` | Mics on or near the drone. Useful for [loudness](#how-loud-a-drone-is), not for range |
| **RWDA** (rotary-wing drone acoustic) | Drone sounds + natural environmental noise, open field | IEEE DataPort | Robust detection in noise |
| **Multiclass acoustic drone dataset** (2025) | 3,200 recordings from 32 UAV types, ~16,000 s | arXiv 2509.04715 | Multi-class identification |
| **Drone Sound Audio Detection** | Binary drone / unknown | Kaggle | Baseline classifier |
| **Sara Al-Emadi drone audio dataset** | Early drone audio corpus | **Academic and non-commercial use only** (the repo's licence, read 2026-10-19). Fine for benchmarking; a model trained on it can't ship in a sold product without permission | Baseline |
| **FPV drone audio classification dataset** (Saarmets, 2026) | Public WAV recordings of FPV drones, about 660 MB ([GitHub](https://github.com/saarmets/fpv-drone-audio-classification-dataset)) | CC BY 4.0 | In use; see [below](#what-we-train-and-test-on) |
| **batear-datasets** | Mavic recordings, clips captured on Batear boards, and urban and rural negatives ([GitHub](https://github.com/batear-io/batear-datasets)) | MIT | Clips from the same chip and mic family as our listener |
| **AcousticPrint** | 5 commercial drones recorded at ~66 ft, 4 more from YouTube, plus vehicles, bees and speech as negatives | No licence stated; ask the authors before reuse | Open-set rejection of unknown sounds; see [Open-source projects]({{ site.baseurl }}{% link research/open-source-builds.md %}#acousticprint) |
| **Western Sydney 24-mic localization** | Multi-mic recordings with GPS flight logs | Research release | Testing bearings and triangulation offline |

## What we train and test on

All of these are downloaded and converted. The recordings stay outside this repo; the scripts that fetch, cut and score them are in [`tools/detector`](https://github.com/paulrenzi/tripwire/tree/main/tools/detector).

| Set | What is in it | Licence | How we use it |
|---|---|---|---|
| **[FPV set](https://github.com/saarmets/fpv-drone-audio-classification-dataset)** (Saarmets) | 48 minutes of 5 in and 7 in FPVs, plus wind, cars, trimmers and leaf blowers | CC BY 4.0 | Train and test |
| **[batear-datasets](https://github.com/batear-io/batear-datasets)** | 4 in and 5 in FPVs, Mavic, Mini 4 Pro, rural nights | MIT | Train and test |
| **[Acoustic UAV field recordings](https://zenodo.org/records/21935566)**: FPV part | FPVs flown outdoors on three days, including a **ten-inch** | CC BY 4.0 | Train and test. The closest open recordings to a fiber-optic FPV |
| Same record: "general UAV" part | At an air base. It sounds like **large propeller aircraft, not small drones**: one line near 90–125 Hz that slides smoothly | CC BY 4.0 | Train as "not an FPV" |
| Same record: "electric UAV" part | Roadside recorders with 8 mics. **Air-raid sirens** run through at least six of the eight recordings, some of them inside stretches labelled as drone | CC BY 4.0 | Backgrounds with sirens. Drone parts for testing only, with the sirens cut out |
| **[Fraunhofer IDMT](https://zenodo.org/records/17525811)** | 82 minutes of DJI Phantom, DJI Mavic and Align flights with **measured distance**, 2 to 768 ft | CC BY 4.0 | Train and test |
| **[Salford DroneNoise](https://salford.figshare.com/articles/dataset/DroneNoise_Database/22133411)** | DJI FPV, Mini 3 Pro, M300 and Typhoon flights | CC BY 4.0 | Train and test |
| **[ITU ARIS Lab](https://zenodo.org/records/22682339)** | Several drones outdoors, from a few feet to about 1.2 mi | CC BY 4.0 | Test |
| **[Northeastern US soundscapes](https://zenodo.org/records/7079380)** | 285 hours of a bird sanctuary in Ithaca, NY; we use 30 | CC BY 4.0 | False alarms, on days the detector never trained on |
| **Seven bird-survey collections** | 105 hours outdoors: [Hawaii](https://zenodo.org/records/7078499), [Sierra Nevada](https://zenodo.org/records/7525805), [US west coast](https://zenodo.org/records/10895837), [New England](https://zenodo.org/records/20038954), [coffee farms in Colombia and Costa Rica](https://zenodo.org/records/7525349), [Kenya](https://zenodo.org/records/10943500) and the [Peruvian Amazon](https://zenodo.org/records/7079124) | CC BY 4.0 | False alarms. Two whole places are kept out of each training run and used only as a test |
| **[SONYC-Backgrounds](https://zenodo.org/records/5129078)** | 1.5 hours from 15 street sensors in New York City | CC BY 4.0 | False alarms, as above |
| **[AeroSonicDB](https://zenodo.org/records/10215080)** | 625 clips of low-flying aircraft and 1,270 without one, plus 3 hours outdoors in Adelaide | CC BY-NC 4.0 (non-commercial) | Train as "not an FPV". 99 aircraft clips are kept for testing |
| **[16-microphone drone set](https://zenodo.org/records/23613504)** | 200 recordings of a hovering DJI Flip, 73 without a live drone. We use one microphone | CC BY 4.0 | Train |
| **[FSD50K](https://zenodo.org/records/4060432)** | 200 kinds of everyday sound. We took 7,177 clips, only those marked CC0 or CC BY | per clip | Other sounds. Replaces ESC-50, which is non-commercial |
| **[Lund](https://vision.maths.lth.se/drone_sound/)** | Drone flights with measured distance | not cleared for training | Test only |

## Fiber-optic FPV sound

- **What we hold:** 25 seconds of confirmed fiber-optic FPVs in flight (16 close in, 9 taking off and flying away over hills), about 6 seconds far off, and 27 seconds that are probably one. The confirmed clips come from public-domain US military video of a January 2026 demonstration. Three of the probable ones are launches in a Kyiv Independent documentary about a fiber-optic drone crew. Each cut was checked against the picture. We only test on them, never train.
- **Two more test clips, not fiber:** 27 seconds of FPVs racing at a Ukrainian military drone competition, and 8 seconds of a Mavic taking off. Both were filmed from the ground.
- **Public video is nearly used up.** We searched the military and documentary videos we could find. Most have music or a narrator over the drone, and the usable ones give a few seconds each.
- **Not everything that hums is a drone.** Edited clips often carry music, and its steady notes look like propeller lines. We found that in five videos of these drones and left them out.
- **Its hum:** about 325–340 Hz climbing and about 400 Hz passing close. That matches what bench data predicts for a 10 in propeller lifting 8–11 lb (295–430 Hz).
- **Limits:** a camera mic at an unknown distance, with automatic gain. It can show whether a detector notices a fiber-optic FPV. It says nothing about range or loudness.
- **Best lead:** a Ukrainian set ([arXiv 2608.14287](https://arxiv.org/abs/2608.14287)) from the Zvook project holds more than 300,000 nine-second field recordings. Its small-drone class includes fiber-optic FPVs. The paper gives no public download.

## How loud a drone is

| Drone | Propellers | Low throttle | High throttle |
|---|---|---:|---:|
| DJI F450 | 9.4 in | 76.9 dBA | 91.8 dBA |
| DJI F330 | 8 in | 74.9 dBA | 88.3 dBA |

Loudest level at about 3 ft, indoors ([arXiv 2510.15383](https://arxiv.org/abs/2510.15383), Table 5). These are light camera-drone frames. **No loudness has been found for a loaded 10–13 in FPV.**

## How the detector does so far

The detector is a very small neural net, sized to run on the listener's own radio chip. On December 24 we added outdoor sound from nine new places and had it practice on its own false alarms. We trained it ten times. Each run kept back one group of drone recordings, two whole places and some New York days, and was tested only on those. The two earlier recipes were scored on exactly the same recordings.

{: .warning }
> **Not ready to use.** False alarms are still far above the goal of one a week per post, and nothing here was recorded with our own microphone and housing.

**False alarms, each detector at its own strict setting**

| | With the new places | Before them | Older recipe |
|---|---:|---:|---:|
| Alarms an hour in places it never heard | 0.43 | 1.27 | 3.21 |
| The same, counting repeats within a minute as one | 0.16 | 0.38 | 0.84 |
| Alarms in 23 minutes of roadside sound with air-raid sirens | 0.1 | 1.1 | 3.4 |
| Everyday sound clips that set it off | 2.4% | 2.3% | 3.5% |

**What it hears, with every detector set to one false alarm an hour**

| Share of the time flagged | With the new places | Before them | Older recipe |
|---|---:|---:|---:|
| Confirmed fiber-optic FPV: takeoff, climb and close pass | 100% | 87% | 78% |
| Confirmed fiber-optic FPV flying away over hills | 67% | 34% | 13% |
| Probably fiber-optic FPV | 60% | 45% | 39% |
| Ten-inch FPV | 32% | 19% | 17% |
| FPVs racing, filmed from the ground | 76% | 61% | 55% |

- **More places helped.** The detector gives fewer false alarms where it has never been (lower than the last recipe in 7 of 10 runs, though the size of the gap varies a lot), and at the same false-alarm rate it hears FPVs better.
- **It's still about 27 alarms a week in a new place,** counting repeats within a minute as one. The goal is one.
- **At a usable false-alarm rate it still misses too much.** At one false alarm every five hours it flags the close fiber-optic clips 66% of the time, the one flying away 7% and the ten-inch 4%.
- **False alarms depend on the place.** Sierra Nevada and the New York streets gave none, and the west coast and Hawaii gave the most.
- **Steady hums are the hard part.** Three of the four worst recordings have a hum at about 240–400 Hz that looks like insects at the microphone, the same range as a big FPV. The fourth looks like a machine on mains power. They last minutes, and a passing drone lasts seconds. Ignoring a sound that stays turned out to help only a little: at one false alarm every five hours, the fiber-optic FPV flying away went from 41% to 56% and from 37% to 50% in two checks, and at one an hour it made no difference.
- **Sirens need their own share of the training.** In a first set of ten runs the new sound crowded them out and siren alarms went up. Fixing that cost some hearing: the "probably fiber-optic" clips fell from 79% to 60%.
- **What still fools it:** race cars (24% of clips), singing (14%), motorcycles (9%) and buzzing (7%).

### Two posts that must agree

One post alone is a "maybe". What if an alarm needs two neighbours within 10 seconds of each other? Each post can then be set much more sensitive, because two posts are rarely fooled at the same moment.

| Share of the time flagged | Close fiber FPV | Flying away | Probably fiber | FPVs racing | Ten-inch |
|---|---:|---:|---:|---:|---:|
| One post, about 34 false alarms a week | 98% | 45% | 48% | 43% | 22% |
| **Two posts, one false alarm a week** | **99%** | **75%** | **63%** | **60%** | **38%** |
| The same, if the posts hear the drone independently | 98% | 59% | 42% | 41% | 15% |

- **It's the biggest gain so far, and it needs no new parts,** only a second post. The receiver software now shows a "confirmed" alarm when two posts agree.
- **Both posts have to hear the drone.** That means close together, about 100 ft or less, or one behind the other along its path, so that it passes both within 10 seconds. At 37 mph it covers about 540 ft in that time.
- **How it was tested:** 17 detectors, each on places it never heard, with recordings from the same place laid side by side to stand in for two posts: 9,141 hours of pairs in all. A line for one false alarm a week can't be tested on one post, because there isn't enough sound.
- **What it takes for granted:** that two posts are fooled at different moments. Wind, a truck or a chorus of insects reaches both. The one check we have is good: Amazon recorders running at the same time agreed on a false alarm 0 times in 24 hours, for each of five detectors. Two of our own posts, left out for a week, would settle it.
- **One false alarm a week is per pair.** Ten pairs would give about ten.

### Measured distance

These are camera drones, smaller and quieter than a loaded FPV, kept out of training in four runs of each recipe. Share of the time flagged, with both set to one false alarm an hour:

| | 0–100 ft | 100–200 ft | 200–300 ft | 300–500 ft | 500–800 ft |
|---|---:|---:|---:|---:|---:|
| With the new places | 63% | 48% | 23% | 9% | 0% |
| Before them | 55% | 52% | 34% | 20% | 0% |

**The new detector is probably weaker past 200 ft.** At 300–500 ft it did worse in three of the four pairs, and one pair makes up most of the gap. We don't know why yet. There are only 94 seconds of sound past 500 ft.

### Simulated passes at 37 mph

Share of passes noticed when a drone 100 ft up flies by at the given sideways distance, with the detector at its own strict setting. "Lead" is how much louder the drone is at about 3 ft than the background: a 92 dBA drone over a 52 dBA background has a lead of 40 dB.

| Sound flown | Lead | 0 ft | 150 ft | 300 ft | 500 ft | 800 ft |
|---|---:|---:|---:|---:|---:|---:|
| Confirmed fiber-optic FPV | 30 dB | 78% | 42% | 13% | 6% | 4% |
| | 40 dB | 94% | 94% | 84% | 53% | 13% |
| | 50 dB | 97% | 97% | 97% | 96% | 93% |
| Ten-inch FPV | 30 dB | 20% | 8% | 3% | 5% | 3% |
| | 40 dB | 44% | 29% | 21% | 15% | 4% |
| | 50 dB | 54% | 49% | 47% | 33% | 24% |

- **The two rows disagree by a lot, and we don't know which is nearer the truth.** The fiber-optic row rests on two short clips from a camera close to the drone. The ten-inch row uses many more recordings.
- These are a little lower than the figures first posted on December 24, because that detector gave more false alarms in new places.
- The simulation leaves out trees, the ground and wind on the microphone.

The full reports, including the earlier recipes, are in [`tools/detector/runs`](https://github.com/paulrenzi/tripwire/tree/main/tools/detector/runs/2026-12-24).

## The real gap

{: .warning }
> The original framing mentions an open-source drone sound library from **Ukraine and Norway**. We have **not** found a public download. The Ukrainian half is probably [Zvook's set](#fiber-optic-fpv-sound), which is described in a paper but not posted. Still to check: Squarehead (Norway), Sky Fortress, NATO/DIANA challenges.

- Public datasets are mostly small hobby/commercial quadcopters.
- **Shahed/Geran, Lancet and fiber-optic FPV recordings** are what a military customer cares about, and they are scarce publicly. This is likely the true data bottleneck; partnering with a Ukrainian or Baltic program for recordings matters more than any model architecture.
- **Collecting our own:** the open-source [Batear]({{ site.baseurl }}{% link research/open-source-builds.md %}#batear) detector can save the audio around each alarm to an SD card, a cheap way to gather labelled field recordings.
- **Negative data** (mopeds, chainsaws, generators, tractors, aircraft, wind, rain) from the actual deployment region is just as important, to keep false alarms down.

## Sources

- [DroneAudioset — arXiv 2510.15383](https://arxiv.org/pdf/2510.15383)
- [RWDA — IEEE DataPort](https://ieee-dataport.org/documents/rotary-wing-drone-acoustic-dataset-rwda-dataset)
- [Zvook battlefield set — arXiv 2608.14287](https://arxiv.org/abs/2608.14287)
- [Fraunhofer IDMT recordings — Zenodo 17525811](https://zenodo.org/records/17525811)
- [Salford DroneNoise Database — Ramos-Romero, Torija Martinez, Green and Asensio, doi 10.17866/rd.salford.22133411.v3](https://salford.figshare.com/articles/dataset/DroneNoise_Database/22133411), CC BY 4.0
- [Ukraine's 'Kill Zone' — The Kyiv Independent, June 2026](https://archive.org/details/ukraines-kill-zone-06-26-2026)
- [Ukraine's Drone Games — The Kyiv Independent, July 2026](https://archive.org/details/01-ukraines-drone-games-07-08-2026)
- [Russian Army drone team report, February 2025](https://archive.org/details/youtube-_JKWKfP4VU4) (the Mavic takeoff)
- Bird-survey collections, all CC BY 4.0: [Navine and others, Hawaii](https://zenodo.org/records/7078499); [Clapp and others, Sierra Nevada](https://zenodo.org/records/7525805); [Weldy and others, California, Oregon and Washington](https://zenodo.org/records/10895837); [Panwar and others, eastern North America](https://zenodo.org/records/20038954); [Vega-Hidalgo and others, Colombia and Costa Rica](https://zenodo.org/records/7525349); [Kahl and others, Kenya](https://zenodo.org/records/10943500); [Hopping and others, Amazon](https://zenodo.org/records/7079124)
- [SONYC-Backgrounds — Cramer, Cartwright, Pishdadian and Bello](https://zenodo.org/records/5129078), CC BY 4.0
- [AeroSonicDB (YPAD-0523) — Downward](https://zenodo.org/records/10215080), CC BY-NC 4.0
- [16-channel small-drone set — Wang, Chen, Chen and Liu](https://zenodo.org/records/23613504), CC BY 4.0
- [Acoustic UAV field recordings — Zenodo 21935566](https://zenodo.org/records/21935566)
- [Multiclass acoustic dataset — arXiv 2509.04715](https://arxiv.org/pdf/2509.04715)
- [Kaggle — Drone Sound Audio Detection](https://www.kaggle.com/datasets/amineipad/drone-sound-audio-detection)
- [Sara Al-Emadi — Drone Audio Dataset](https://saraalemadi.com/2019/01/12/drone-audio-dataset/)
