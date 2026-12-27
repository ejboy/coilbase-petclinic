# PetClinic PostgreSQL comparison • 2026-12-27

Protocol `petclinic-http-v1`

Linux 6.8.0-134-generic x86_64, openjdk version "25.0.4.1" 2026-08-18 LTS, Serial GC, 64–256 MiB heap.
Launch order rotates across rounds (4 total). Each launch runs one warmup cycle and 20 measured cycles, followed by 10 quiet seconds. Each cycle reads eight paths sequentially.

Values show the median and range across launches. Readiness ends at the first complete owner 1 response containing Franklin. RSS uses the median of one-second samples per launch. Deployment size counts the application and library JARs.

![Readiness, quiet RSS and deployment size by deployment](comparison.svg)

| Deployment | Owner ready (ms) | Quiet RSS (MiB) | Workload + quiet RSS (MiB) | Bytes |
| --- | ---: | ---: | ---: | ---: |
| coilbase-0.5.0 | 2275.13 (1987.69–2602.49) | 125.62 (125.16–138.81) | 125.62 (125.16–138.81) | 9,848,699 |
| spring-4.2.1 | 14377.91 (13772.71–15564.02) | 298.84 (290.93–300.57) | 298.84 (290.93–300.57) | 66,809,268 |

## Per-path latency

Each launch contributes its median in milliseconds.

| Path | coilbase-0.5.0 | spring-4.2.1 |
| --- | ---: | ---: |
| `/` | 1.94 (1.81–2.18) | 7.66 (7.18–8.90) |
| `/owners/find` | 1.96 (1.63–2.36) | 9.33 (8.76–9.85) |
| `/owners?lastName=Franklin` | 12.26 (11.55–13.03) | 34.54 (32.80–35.14) |
| `/owners/1` | 6.91 (5.98–7.28) | 22.71 (21.04–23.60) |
| `/owners/1/edit` | 6.72 (5.76–7.44) | 21.55 (21.08–21.91) |
| `/owners/1/pets/new` | 7.98 (7.61–9.05) | 42.81 (40.79–45.06) |
| `/vets.html` | 2.05 (1.93–2.25) | 13.63 (12.94–14.16) |
| `/vets` | 2.92 (2.66–2.99) | 5.55 (4.59–5.85) |

See [the run record](results.json) for versions, hashes, launch order, response sizes and individual measurements.
These are whole-application observations. Compare runs with the same host, fixtures and workload.
