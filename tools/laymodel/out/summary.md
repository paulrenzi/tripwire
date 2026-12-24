## Plan
front darts 16 (open-ground plan 13), relays per trunk [0, 0], total 16
planned net with no errors: worst warning 60 s, 16 of 16 darts reach the unit
the last plan (radio trunks, +/-45): 13 front darts and 12 relays

| Sortie | Darts | Miles | Minutes | Battery used |
|---|---|---|---|---|
| 1 | F2 F1 F3 | 2.9 | 8.0 | 71% |
| 2 | F4 F5 F6 | 2.7 | 7.6 | 66% |
| 3 | F7 F8 | 2.4 | 6.7 | 53% |
| 4 | F15 F16 F14 | 2.6 | 7.3 | 65% |
| 5 | F13 F12 F11 | 2.6 | 7.3 | 63% |
| 6 | F10 F9 | 2.4 | 6.6 | 53% |
planned lay: 1.1 h with 6 packs and a 2-channel charger; 4.2 h with 2 packs and 1 channel

## Wind: sorties needed for the planned darts (wind toward the enemy, plus the gust margin)
- 0 mph: 4
- 5 mph: 6
- 9 mph: 6
- 12 mph: 6
- 15 mph: 7
- 18 mph: 8

## Simulated lays (1000 each)
| Case | Whole | Survives any one loss | Darts used | 90th pct darts | Sorties | Hours | Worst warning, 10th pct | Drones lost | Survives a fiber cut |
|---|---|---|---|---|---|---|---|---|---|
| Last plan: radio trunks, +/-45, GPS jammed, confirm | 99% | 96% | 35.4 | 41 | 10.2 | 2.6 h | 58 s | 0.20 | - |
| This plan, GPS working, no confirm | 7% | 3% | 16.4 | 19 | 6.1 | 1.1 h | none (a track no dart hears) | 0.12 | 50% |
| This plan, GPS working, confirm | 100% | 94% | 20.9 | 25 | 7.4 | 1.5 h | 60 s | 0.15 | 99% |
| This plan, GPS jammed, confirm | 99% | 90% | 22.8 | 27 | 8.1 | 1.7 h | 58 s | 0.17 | 97% |
|   landings 95% upright | 100% | 94% | 20.2 | 24 | 7.3 | 1.4 h | 58 s | 0.14 | 99% |
|   radio hop 800 ft, not 980 | 100% | 92% | 27.2 | 32 | 8.9 | 2.1 h | 58 s | 0.17 | 97% |
|   compass 4 degrees, not 2 | 89% | 82% | 23.6 | 28 | 8.3 | 1.8 h | none (a track no dart hears) | 0.16 | 96% |
|   1 fiber in 5 breaks while laid | 98% | 87% | 23.8 | 29 | 8.6 | 2.0 h | 58 s | 0.19 | 94% |
|   15 mph wind | 99% | 90% | 22.9 | 28 | 9.6 | 2.4 h | 58 s | 0.20 | 97% |
|   14 F, packs not warmed | 99% | 88% | 22.9 | 27 | 14.5 | 4.8 h | 58 s | 0.27 | 98% |

demo lay (seed 7210): 21 darts, 7 sorties, 1.3 h, worst warning 62 s
