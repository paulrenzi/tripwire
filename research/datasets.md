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
| **[FSD50K](https://zenodo.org/records/4060432)** | 200 kinds of everyday sound. We took 7,177 clips, only those marked CC0 or CC BY | per clip | Other sounds. Replaces ESC-50, which is non-commercial |
| **[Lund](https://vision.maths.lth.se/drone_sound/)** | Drone flights with measured distance | not cleared for training | Test only |

## Fiber-optic FPV sound

- **What we hold:** 25 seconds of confirmed fiber-optic FPVs in flight (16 close in, 9 taking off and flying away over hills), about 6 seconds far off, and 27 seconds that are probably one. The confirmed clips come from public-domain US military video of a January 2026 demonstration. Three of the probable ones are launches in a Kyiv Independent documentary about a fiber-optic drone crew. Each cut was checked against the picture. We only test on them, never train.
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

The detector is a very small neural net, sized to run on the listener's own radio chip. We trained it 20 times with the sets above, each time holding out one group of recordings and some days of outdoor sound, and 18 times with the older recipe (ESC-50, none of the new sets) for comparison. That was two full rounds of the same runs. In the first round a 12-second drone recording had slipped into the background sounds of both recipes; the second round leaves it out. All figures average the two rounds, at the strict alarm line, set just above the loudest false match on outdoor hours kept apart from the test.

{: .warning }
> **Not ready to use.** False alarms are far above the goal of one a week per post, and nothing here was recorded with our own microphone and housing.

| Test, never trained on | New recipe | Old recipe |
|---|---:|---:|
| Confirmed fiber-optic FPV, takeoff, climb and close pass: average share of the time flagged | 83% | 83% |
| The same drone far off: runs that noticed it | 1 of 18 | 1 of 18 |
| Ten-inch FPV flying low: recordings noticed | 6.9 of 7 | 6.5 of 7 |
| Ten-inch FPV at 98 ft: recordings noticed | 4.6 of 6 | 5.0 of 6 |
| False alarms outdoors, scaled to a week | about 20 | about 39 |
| Alarms in 23 minutes of roadside sound with air-raid sirens | 1.6 | 8.0 |
| Everyday sound clips that set it off | 2.3% | 3.5% |

- **The new sounds didn't make it better at hearing fiber-optic FPVs.** The two recipes are level on those clips. The new one has two advantages: sirens fool it far less, and its everyday sounds are openly licensed.
- **False alarms are the main problem, and one round can't measure them.** The new recipe gave 26 a week in one round and 14 in the other; the old one gave 17 and then 62. The figures come from only 30 different outdoor hours, all at one bird sanctuary. Recordings from seven more places are being added.
- **What still fools it:** race cars (24% of clips), singing (14%), buzzing (9%) and motorcycles (8%).

### Simulated passes at 37 mph

Share of passes noticed when a drone 100 ft up flies by at the given sideways distance. "Lead" is how much louder the drone is at about 3 ft than the background: a 92 dBA drone over a 52 dBA background has a lead of 40 dB.

| Sound flown | Lead | 0 ft | 150 ft | 300 ft | 500 ft | 800 ft |
|---|---:|---:|---:|---:|---:|---:|
| Confirmed fiber-optic FPV | 30 dB | 94% | 70% | 31% | 8% | 11% |
| | 40 dB | 98% | 98% | 95% | 77% | 30% |
| | 50 dB | 99% | 99% | 99% | 98% | 96% |
| Ten-inch FPV | 30 dB | 28% | 14% | 5% | 4% | 1% |
| | 40 dB | 50% | 39% | 30% | 15% | 12% |
| | 50 dB | 63% | 59% | 53% | 43% | 29% |

- **The two rows disagree by a lot, and we don't know which is nearer the truth.** The fiber-optic row rests on two short clips from a camera close to the drone. The ten-inch row uses many more recordings.
- At 60 mph the figures are slightly lower. Speed matters much less than loudness.
- The simulation leaves out trees, the ground and wind on the microphone.

### Measured distance

One run in each round held out every Fraunhofer flight. These are camera drones, smaller than a loaded FPV. Share of seconds flagged:

| Drone | 0–100 ft | 100–200 ft | 200–300 ft | 300–500 ft | 500–800 ft |
|---|---:|---:|---:|---:|---:|
| DJI Phantom 4 | 45% | 54% | 25% | 15% | 0% |
| DJI Mavic | 57% | 42% | – | – | – |
| Align | 28% | 45% | 55% | 16% | – |

A dash means there was little or no recording at that distance. The full reports are in [`tools/detector/runs`](https://github.com/paulrenzi/tripwire/tree/main/tools/detector/runs/2026-12-24).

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
- [Acoustic UAV field recordings — Zenodo 21935566](https://zenodo.org/records/21935566)
- [Multiclass acoustic dataset — arXiv 2509.04715](https://arxiv.org/pdf/2509.04715)
- [Kaggle — Drone Sound Audio Detection](https://www.kaggle.com/datasets/amineipad/drone-sound-audio-detection)
- [Sara Al-Emadi — Drone Audio Dataset](https://saraalemadi.com/2019/01/12/drone-audio-dataset/)
