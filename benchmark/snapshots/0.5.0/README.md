# CoilBase 0.5.0 comparison inputs

**Availability:** Unreleased (0.5.0-SNAPSHOT).

The compatibility run used Java 25, the [PetClinic port at 1d479fc](https://github.com/ejboy/coilbase-petclinic/commit/1d479fc89a6d712ee1f57caf17a5fe27561fa21e)
with only the CoilBase version changed, and the [CoilBase candidate at 7a666f5](https://github.com/PVRLabs/coilbase/commit/7a666f5ddde5dc1ac44bddc600c25d84ac732924).
The Spring reference keeps the original upstream revision. The [patch](spring-boot.patch)
changes only the Boot parent from 4.1.0 to 4.2.1.

## Reproduce the H2 contract

Install the candidate with `mvn clean install` from the CoilBase checkout.
From this PetClinic checkout, use a fresh directory for Spring.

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
difference remains. The Spring build skipped its own test suite. A matched
PostgreSQL run is still pending.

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
or memory changes. Spring caches vet reads. The port loads specialties once
per vet. Compare those paths separately before attributing a difference to
either framework. The original Linux PostgreSQL results used a different
host, database and RSS window. This pilot cannot establish a trend against
those historical measurements or isolate the effect of the Boot upgrade.
