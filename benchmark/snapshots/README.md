# PetClinic comparisons by CoilBase version

[Run and publish a release comparison](../RELEASES.md) with the shared H2 and PostgreSQL runner.

| CoilBase | Spring Boot | Environment | Evidence |
| --- | --- | --- | --- |
| 0.1.0-preview4 | 4.1.0 | PostgreSQL, 1 vCPU, 1 GiB | [Original comparison](../README.md) |
| 0.1.0-preview5 | 4.1.0 and 4.1.2 | PostgreSQL, separate JVM AOT study | [AOT study](../aot-experiment/README.md) |
| 0.5.0-SNAPSHOT | 4.2.1 | Local H2 preparation | [Inputs and checks](0.5.0/README.md) |
| 0.5.0 | 4.1.0 and 4.2.1 | PostgreSQL 18.7, Ubuntu VM, 1 vCPU, 1 GiB | [Dependency comparison](0.5.0/2026-12-27-327e020/dependency-comparison/README.md), [release comparison](0.5.0/2026-12-27-327e020/release-comparison/README.md), [inputs](0.5.0/2026-12-27-327e020/inputs.md) |

For each release, add a dated run under `<coilbase-version>/<date>-<revision>/`.
Retain previous runs. Record exact source revisions, patches, deployment hashes,
dependency trees, Java and database versions, machine settings, workload and
contract results. Keep experimental JVM modes in separate series.

Use [the PostgreSQL procedure](../REPRODUCING.md) with the same read paths,
heap limits and fixture checks for every application. Rebuild the previous
CoilBase version on the same application revision when compatible. Run it
alongside the candidate and Spring reference in rotating order, with at least
three independent launches each. Report each run and the median and range
across launches for database-backed readiness, RSS and per-path latency.
Record response sizes, failures and complete deployment sizes. Keep quiet
RSS separate from the historical workload-plus-quiet calculation.

If the Spring parent changes, rerun the previous parent on the same source
to separate Spring changes from CoilBase changes. Label any fixture, host,
cache, workload or application changes that break comparability.
