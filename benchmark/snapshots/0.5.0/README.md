# CoilBase 0.5.0 comparison inputs

This record covers the pre-release CoilBase 0.5.0-SNAPSHOT experiments.
The published 0.5.0 artifacts have a separate [PostgreSQL comparison](2026-12-27-327e020/release-comparison/README.md).

The compatibility run used Java 25, the [PetClinic port at 1d479fc](https://github.com/ejboy/coilbase-petclinic/commit/1d479fc89a6d712ee1f57caf17a5fe27561fa21e)
with only the CoilBase version changed, and the [CoilBase candidate at 7a666f5](https://github.com/PVRLabs/coilbase/commit/7a666f5ddde5dc1ac44bddc600c25d84ac732924).
The Spring reference keeps the original upstream revision. The [patch](spring-boot.patch)
changes only the Boot parent from 4.1.0 to 4.2.1.

## Reproduce the H2 contract

Install the candidate with `mvn clean install` from the CoilBase checkout.
Use a PetClinic checkout at `1d479fc` with its CoilBase dependency set to
`0.5.0-SNAPSHOT` and a fresh directory for Spring.

```sh
spring=$(mktemp -d)/spring
bash benchmark/scripts/fetch-reference.sh "$spring"
git -C "$spring" apply "$PWD/benchmark/snapshots/0.5.0/spring-boot.patch"
(cd "$spring" && mvn -DskipTests clean package)
mvn clean package
python3 scripts/check.py
python3 contract/run.py --spring-jar "$spring/target/spring-petclinic-4.0.0-SNAPSHOT.jar"
```

The packaged checks and [shared H2 contract](../../../contract/README.md)
passed, including committed rows and restart. The known flash consumption
difference remains. The Spring build skipped its own test suite.

## PostgreSQL contract

On 2026-12-26 the version-only candidate and the pinned Boot 4.2.1 build
passed the [shared PostgreSQL checks](../../../contract/README.md) on
Java 25 with two disposable databases on local PostgreSQL 16.4. The runner
verified committed rows and persistence after restart for both applications.
It also confirmed that visiting another owner page can consume the CoilBase
flash message before the redirect target. This candidate run was a contract
check on the development host.

## Local H2 pilot

On 2026-12-26, three rotating rounds compared freshly built applications on
macOS 15.8.3 x86-64 with Temurin 25.0.4.1, Serial GC and a 64–256 MiB heap.
Each launch used a fresh H2 file initialized before timing from the port's
fixtures, with the driver packaged by each application. Spring used its
extracted layout. The CoilBase candidate changed only the dependency version.

Readiness ends at the first complete owner 1 response containing Franklin.
After one warmup cycle, the [workload](../../scripts/workload.py) ran 20
serial cycles over eight paths. All 1,440 measured responses passed the
status and content checks. RSS is the median of five one-second samples
after the workload. Values show the median across launches with the range.

| Build | Owner ready (s) | Quiet RSS (MiB) | Vet JSON (ms) | JAR and libraries (bytes) |
| --- | ---: | ---: | ---: | ---: |
| CoilBase 0.1.0-preview4 | 1.049 (1.025–1.111) | 131.9 (130.8–137.0) | 2.67 (2.53–3.95) | 9,785,211 |
| CoilBase 0.5.0-SNAPSHOT | 1.021 (1.019–1.028) | 130.1 (129.4–130.3) | 2.59 (2.57–2.70) | 9,836,157 |
| Spring Boot 4.2.1 | 6.223 (6.218–6.374) | 494.2 (477.1–527.8) | 1.95 (1.91–2.18) | 66,809,268 |

The candidate added 50,946 bytes with the same library count. Three launches
on a shared development machine give limited evidence about small timing
or memory changes. Spring cached vet reads. This version of the port loaded
specialties once per vet. Compare those paths separately before attributing a difference to
either framework. The original Linux PostgreSQL results used a different
host, database and RSS window. This pilot cannot establish a trend against
those historical measurements or isolate the effect of the Boot upgrade.

## Vet cache experiment

On 2026-12-26 we compared two builds of the 0.5.0-SNAPSHOT port with
batched specialty reads. The [control patch](uncached-vets.patch) bypasses
both Caffeine lookups and calls the same loaders directly. Both builds
construct the caches and use byte-identical runtime libraries. This isolates
reuse of query results. The [earlier H2 pilot](#local-h2-pilot) used the
original per-vet specialty query and a different workload.

| Path | First, off (ms) | First, on (ms) | Repeat, off (ms) | Repeat, on (ms) |
| --- | ---: | ---: | ---: | ---: |
| `/vets.html` | 20.62 | 22.20 | 1.82 | 0.82 |
| `/vets.html?page=2` | 4.82 | 4.74 | 1.77 | 0.80 |
| `/vets` | 35.92 | 36.15 | 1.59 | 0.95 |

Repeat requests were faster with caching on all three paths in each paired
round. First requests showed no consistent benefit. The first HTML request
also initializes code shared by both pages, so comparing the two pages
directly would be misleading. See the [migration guide](../../../docs/migration.md#replacing-cacheable-with-caffeine)
for the SQL counts and cache policy.

The [runner](vet-cache.py) alternated launch order over four paired rounds
on macOS 15.8.3 x86-64 with Temurin 25.0.4.1, Serial GC, a 64–256 MiB heap,
H2 2.5.250 and Caffeine 3.2.4. Each JVM used a fresh H2 file with six vets.
After checking owner 1 for readiness, the runner requested the three paths
in table order, once each and then 50 more times serially. All 1,224 vet
requests passed status, URL and content checks. The table shows medians
across four launches per build, using each launch's first observation and
median of 50 repeats. See [per-launch results](vet-cache.csv).

These local HTTP timings include JVM warmup and rendering. They describe
a small read-only fixture on a shared machine. The experiment did not
measure throughput, cache memory cost or Spring performance.

### Reproduce the cache comparison

From the PetClinic checkout containing this experiment, install the CoilBase
snapshot as described above. Build the control in a temporary directory.
Its tests are skipped because the normal tests assert cache hits.
Shell redirection saves a fresh CSV in that directory and leaves the published
[measurements](vet-cache.csv) unchanged.

```sh
mvn clean verify
off=$(mktemp -d)
cp -R src pom.xml LICENSE THIRD-PARTY-NOTICES.md FONT-LICENSE.txt "$off/"
patch="$PWD/benchmark/snapshots/0.5.0/uncached-vets.patch"
(cd "$off" && git apply "$patch" && mvn -DskipTests package)
python3 benchmark/snapshots/0.5.0/vet-cache.py "$off/target" > "$off/vet-cache.csv" &&
    printf 'Results saved in %s\n' "$off/vet-cache.csv"
```
