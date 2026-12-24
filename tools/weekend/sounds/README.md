# Drone sounds for the speaker test

Played by the weekend logger's Speaker panel. Both come from [batear-datasets](https://github.com/batear-io/batear-datasets) (MIT, see `LICENSE-batear-datasets.txt`), cut, high-passed at 120 Hz to drop wind rumble, and normalised to about -1 dBFS peak.

| File | Source | Segment |
|---|---|---|
| `mini.mp3` | `field-tests/DJI/mini-4-pro/20260428/2474750763FAA288_20260428_080410.WAV`, DJI Mini 4 Pro, 4.7-13 m from the recorder | 28-42 s, steady 216 Hz rotor tone |
| `fpv.mp3` | `field-tests/FPV/5inch_resampled/20260415_192501.wav`, 5-inch FPV, distance not recorded | 1-8 s, tones near 740 and 1480 Hz |

## Bench test and fiber-optic FPV

Made for `bench.html` and, for `fiber-close.mp3`, the logger. Each is looped to 20 s at the same average level.

| File | Source | Should alarm |
|---|---|---|
| `fiber-takeoff.mp3` | fiber-optic FPV taking off, U.S. Army video, [DVIDS 994341](https://www.dvidshub.net/video/994341), public domain | yes |
| `fiber-close.mp3` | the same drone passing close, same video | yes |
| `traffic.mp3` | "traffic ambience.wav" by pawsound, [Freesound 154858](https://freesound.org/s/154858/), CC0 | no |
| `countryside.mp3` | batear-datasets, `field-tests/ambient/rural/20230701_054200.WAV`, MIT | no |

Never train on the two fiber clips. They are part of the detector's only fiber test.
