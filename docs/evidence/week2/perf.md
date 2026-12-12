# Day 9 Traversal Timing

Measured locally on 2026-12-12 with Python 3.14.7 and the clean seed graph at `as_of=2026-06-01`. The graph was built once before timing; each operation was then run 20 times using `time.perf_counter()`.

| Operation | Input | Runs | Median | Worst |
| --- | --- | ---: | ---: | ---: |
| Full BOM explosion | `GEARBOX-ASSY-001.C` | 20 | 0.3391 ms | 2.0712 ms |
| Housing where-used | `GBX-HSG-001.B` | 20 | 0.0205 ms | 0.0692 ms |

These are measurements of this local run and dataset only; they are not scale or production-performance claims. Snapshot hash during measurement: `1be18a2de063e4e60481adb47d5138357c7cfe7a90637a9281ad97e60289ff56`.
