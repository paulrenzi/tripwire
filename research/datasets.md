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
| **[ITU ARIS Lab](https://zenodo.org/records/22682339)** | Several drones outdoors, from a few feet to about 1.2 mi | CC BY 4.0 | Test |
| **[Northeastern US soundscapes](https://zenodo.org/records/7079380)** | 285 hours of a bird sanctuary in Ithaca, NY; we use 30 | CC BY 4.0 | False alarms, on days the detector never trained on |
| **[FSD50K](https://zenodo.org/records/4060432)** | 200 kinds of everyday sound. We took 7,177 clips, only those marked CC0 or CC BY | per clip | Other sounds. Replaces ESC-50, which is non-commercial |
| **[Lund](https://vision.maths.lth.se/drone_sound/)** | Drone flights with measured distance | not cleared for training | Test only |

## Fiber-optic FPV sound

- **What we hold:** 16 seconds of a confirmed fiber-optic FPV flying close, about 6 seconds of it far off, and 16 seconds that are probably one. All of it comes from public-domain US military video of a January 2026 demonstration, and each cut was checked against the picture. We only test on it, never train.
- **Its hum:** about 325–340 Hz climbing and about 400 Hz passing close. That matches what bench data predicts for a 10 in propeller lifting 8–11 lb (295–430 Hz).
- **Limits:** a camera mic at an unknown distance, with automatic gain. It can show whether a detector notices a fiber-optic FPV. It says nothing about range or loudness.
- **Best lead:** a Ukrainian set ([arXiv 2608.14287](https://arxiv.org/abs/2608.14287)) from the Zvook project holds more than 300,000 nine-second field recordings. Its small-drone class includes fiber-optic FPVs. The paper gives no public download.

## How loud a drone is

| Drone | Propellers | Low throttle | High throttle |
|---|---|---:|---:|
| DJI F450 | 9.4 in | 76.9 dBA | 91.8 dBA |
| DJI F330 | 8 in | 74.9 dBA | 88.3 dBA |

Loudest level at about 3 ft, indoors ([arXiv 2510.15383](https://arxiv.org/abs/2510.15383), Table 5). These are light camera-drone frames. **No loudness has been found for a loaded 10–13 in FPV.**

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
- [Acoustic UAV field recordings — Zenodo 21935566](https://zenodo.org/records/21935566)
- [Multiclass acoustic dataset — arXiv 2509.04715](https://arxiv.org/pdf/2509.04715)
- [Kaggle — Drone Sound Audio Detection](https://www.kaggle.com/datasets/amineipad/drone-sound-audio-detection)
- [Sara Al-Emadi — Drone Audio Dataset](https://saraalemadi.com/2019/01/12/drone-audio-dataset/)
