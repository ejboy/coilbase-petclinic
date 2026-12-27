# PetClinic PostgreSQL comparison • 2026-12-27

Protocol `petclinic-http-v1`

Linux 6.8.0-134-generic x86_64, openjdk version "25.0.4.1" 2026-08-18 LTS, Serial GC, 64–256 MiB heap.
Launch order rotates across rounds (4 total). Each launch runs one warmup cycle and 20 measured cycles, followed by 10 quiet seconds. Each cycle reads eight paths sequentially.

Values show the median and range across launches. Readiness ends at the first complete owner 1 response containing Franklin. RSS uses the median of one-second samples per launch. Deployment size counts the application and library JARs.

![Readiness, quiet RSS and deployment size by deployment](comparison.svg)

| Deployment | Owner ready (ms) | Quiet RSS (MiB) | Workload + quiet RSS (MiB) | Bytes |
| --- | ---: | ---: | ---: | ---: |
| coilbase-0.1.0-preview4 | 2305.55 (2180.28–2440.75) | 132.16 (126.24–141.45) | 132.16 (126.24–141.45) | 9,788,797 |
| coilbase-0.5.0 | 2118.14 (2046.81–2434.80) | 133.34 (125.86–144.99) | 133.34 (125.86–144.99) | 9,842,972 |
| spring-4.1.0 | 14961.78 (13153.23–15218.16) | 298.72 (296.61–307.39) | 298.72 (296.61–307.38) | 65,548,435 |
| spring-4.2.1 | 15055.26 (14232.26–15846.53) | 295.45 (294.85–298.72) | 295.44 (294.85–298.72) | 66,809,268 |

## Per-path latency

Each launch contributes its median in milliseconds.

| Path | coilbase-0.1.0-preview4 | coilbase-0.5.0 | spring-4.1.0 | spring-4.2.1 |
| --- | ---: | ---: | ---: | ---: |
| `/` | 2.16 (1.93–2.56) | 1.97 (1.67–2.29) | 7.17 (6.68–7.93) | 7.79 (7.31–9.27) |
| `/owners/find` | 1.92 (1.77–2.23) | 1.88 (1.76–2.50) | 9.28 (8.70–9.71) | 9.10 (8.90–11.82) |
| `/owners?lastName=Franklin` | 10.70 (10.60–12.06) | 9.92 (9.14–12.21) | 32.15 (30.03–36.82) | 34.99 (31.68–40.18) |
| `/owners/1` | 5.86 (4.98–7.27) | 5.52 (5.24–5.69) | 22.12 (21.10–22.62) | 23.14 (20.22–28.01) |
| `/owners/1/edit` | 6.45 (5.87–7.24) | 6.29 (5.68–6.76) | 19.71 (18.56–20.45) | 21.08 (20.10–26.39) |
| `/owners/1/pets/new` | 7.07 (6.26–7.90) | 6.26 (5.95–7.60) | 41.25 (40.67–42.40) | 45.26 (39.56–51.12) |
| `/vets.html` | 10.10 (9.14–11.47) | 9.78 (9.55–10.10) | 12.81 (12.37–13.55) | 12.69 (12.09–15.95) |
| `/vets` | 10.39 (10.02–11.12) | 9.77 (8.68–11.05) | 5.13 (5.02–6.36) | 5.46 (4.65–6.29) |

See [the run record](results.json) for versions, hashes, launch order, response sizes and individual measurements.
These are whole-application observations. Compare runs with the same host, fixtures and workload.
