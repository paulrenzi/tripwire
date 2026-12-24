# a road running toward the front: 4.03 mi of road

## Plan
posts 21 (one every 1064 ft), fence 10.2 mi in 1 run(s): 58 fence darts, 7 of them tip darts on fiber trunks to a post (7.8 mi of fiber, the longest 5911 ft laid); 58 air-dropped darts in all
per mile of road: 5.2 posts, 14.4 darts; longest route to a post 6 hops; nodes cut off in the plan: 0

## Strike tracks (drone flying in at 60 mph within 60 degrees of the enemy direction, 1025 tracks)
| Guard | Darts | Worst warning | 10th pct | Median | Tracks with a minute (55 s) | 30 s | 10 s |
|---|---|---|---|---|---|---|---|
| Posts only | 21 | 2 s | 4 s | 9 s | 9% | 16% | 43% |
| Posts and fence | 79 | 61 s | 69 s | 102 s | 100% | 100% | 100% |

## Landings within 300 ft of the road (486 spots)
heard by a post 100%, by two or more 24%; distance to the loudest post: median 340 ft, 90th pct 584 ft
landings 600-1,500 ft off the road: heard by a post 13% (the rest only as a drone in, none out)

## One dead node, on the plan
worst single loss leaves 98% of tracks with a minute; 2 of 79 nodes cost more than 2 points
worst single fiber cut leaves 100% of tracks with a minute (the tip still relays to its neighbours by radio)

## Holes between repairs (each dart lost 0.5% a day, each post 1.0%, each fiber cut 1%, found and fixed within 1 day)
dead at a time: mean 0.6; tracks with a minute: mean 100%, worst day 83%; landings heard: mean 99%

## Laying the fence
planned: 58 darts in 22 sorties; 8.4 h with 6 packs and 2 charger channels, 4.3 h with 12 packs and 4
simulated, GPS jammed, confirm, 200 lays: darts 78.1 (9 in 10 within 86), 8.9 of them tip darts (9 in 10 within 11), sorties 29.1, 12.0 h (6 packs) / 5.2 h (12 packs), drones lost 0.54, points left for repair 0.32
tracks with a minute after the lay: mean 100%, lays with at least 97%: 100%

## Costs, ours, small batch (est.)
package: 80 air-dropped darts, 12 tip darts and 7 fiber ends, 25 posts, 14 receivers, outfitted drone with 12 packs and 4 channels: $8880 ($2203 a mile)
one re-lay of the fence: $4980 (78 darts, 8.9 of them tip darts, 0.54 drones, pack wear)
| Power | Fence re-lays a year | Fence | Post cell swaps | Repairs between re-lays | A year | A mile a year |
|---|---|---|---|---|---|---|
| Two cells and side panels | 1.0 | $4980 | $0 | $13712 | $18692 | $4637 |
| One cell and side panels | 2.0 | $9023 | $0 | $12924 | $21947 | $5444 |
| Two cells, no panels | 6.0 | $26833 | $0 | $12858 | $39692 | $9846 |
| One cell, no panels | 12.0 | $48043 | $0 | $12070 | $60113 | $14912 |
posts only, solar: $3526 a year in lost posts ($875 a mile); package 25 posts and 14 receivers $1458

## If the planning numbers are wrong (50 lays each)
| Case | Posts | Air-dropped darts | Per mile | Tracks with a minute, plan | Darts used a lay | Sorties |
|---|---|---|---|---|---|---|
| Plan | 21 | 58 | 19.6 | 100% | 77.7 | 29.0 |
| Drones come within 45 degrees, not 60 | 21 | 53 | 18.4 | 100% | 72.3 | 26.8 |
| Drones come within 75 degrees | 21 | 61 | 20.3 | 100% | 82.6 | 30.4 |
| Radio hop 800 ft, not 980 | 21 | 69 | 22.3 | 100% | 92.3 | 32.8 |
| Hearing 500 ft, not 656 | 31 | 66 | 24.1 | 100% | 84.9 | 31.5 |
| A trunk every 3 mi, not 2 | 21 | 58 | 19.6 | 100% | 77.5 | 26.7 |
| Landings 95% upright, not 85% | 21 | 58 | 19.6 | 100% | 70.7 | 26.4 |
| 1 fiber in 5 breaks while laid, not 1 in 20 | 21 | 58 | 19.6 | 100% | 83.6 | 31.9 |
| The last plan: radio relay trunks | 21 | 93 | 28.3 | 100% | 122.9 | 36.3 |
