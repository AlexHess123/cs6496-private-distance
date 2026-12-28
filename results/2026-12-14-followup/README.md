# Follow-up measurements, December 14

Local runs made after the course report, implemented and run with Codex. Each timing is a single run on one Mac, so treat it as an example rather than a benchmark. The walk is my December 8 recording. These files hold totals, timings and proof counts, not coordinates.

## Adaptive sampling (`sampling/`)

Adaptive sampling drops points along straight stretches and keeps turns.

| Recording | All points / proofs | Every tenth: proofs / metres lost | Adaptive: proofs / metres lost |
| --- | ---: | ---: | ---: |
| Public GPX | 296 / 20 | 3 / 392.3 | 7 / 8.0 |
| Personal walk | 62 / 5 | 1 / 795.4 | 4 / 0.4 |
| Synthetic circle | 1,000 / 67 | 7 / 1.0 | 2 / 31.0 |

The circle is the counterexample: adaptive sampling lost more distance there than taking every tenth point.

## Proving in stages (`sampling/walk-*.jsonl`)

| 1 km goal on the walk | Total | Wait after the final stage |
| --- | ---: | ---: |
| All points, one batch | 12.5 s | 12.5 s |
| Adaptive, one batch | 10.1 s | 10.1 s |
| Adaptive, three stages | 15.3 s | 4.9 s |

Stages shorten the wait at the finish but add total work.

## Speed checks and GPS cleanup (`timed/`, `filtered/`)

The walk contained apparent speeds up to 53.46 mph, which were GPS errors. A plain 25 mph cutoff credited 1,016.94 m. Cleaning up duplicate times and outliers first credited 1,052.38 m, with a peak of 7.74 mph averaged over 10 to 30 seconds. Runkeeper reported about 1,143 m, which is not an independent measurement.

`filtered/simulation.txt` lists the mean error in metres before and after cleanup, over 20 trials per problem on a synthetic 150 m straight walk.

The later field circuit also refuses credit across gaps over 30 seconds and credits only about 886 m of this walk. See [FIELD.md](../../FIELD.md).

## Rerun the parts that need no private data

```sh
python3 zk/gps/adaptive.py samples/public/cerknicko-jezero.gpx
python3 zk/gps/adaptive.py samples/synthetic_circle_1000points.gpx
python3 tests/compare_walk_filters.py
```
