# CoilBase 0.5.0 benchmark inputs

## Builds

| Report | Deployment | Application source and build change |
| --- | --- | --- |
| Dependency comparison | CoilBase 0.1.0-preview4 | PetClinic `1d479fc89a6d712ee1f57caf17a5fe27561fa21e` |
| Dependency comparison | CoilBase 0.5.0 | Same PetClinic revision with only the `coilbase-jex` version set to `0.5.0` |
| Release comparison | CoilBase 0.5.0 | PetClinic `327e020d92e74ddcfa04175e708d82a5f2fed9a3` with only the `coilbase-jex` version changed from `0.5.0-SNAPSHOT` to `0.5.0` |
| Dependency comparison | Spring Boot 4.1.0 | Spring PetClinic `500158f732419217507c7656904b8e6aa1bcc0d6` |
| Both reports | Spring Boot 4.2.1 | Same Spring PetClinic revision with the [Boot parent patch](../spring-boot.patch) |

CoilBase 0.5.0 was built at `2afde4b13e04665edb7c90687030332f4c40aad1`
and published in the PVR Labs Maven repository at `c66d0cb4221094aa18e98834cad778c6e956001a`.
The cached CoilBase JARs and POMs matched the public Maven files byte for byte.
All PetClinic packages used Maven 3.9.9 and Temurin 25.0.4.1 on macOS.
The CoilBase builds ran `mvn -o clean verify`. Spring used
`mvn -DskipTests clean package` and the tools jarmode extraction.
Each report's numeric record includes the runtime JAR inventory and SHA-256 hashes.
The [runtime dependency trees](dependencies/) record Maven's resolved graph.

## Host and fixtures

A fresh Lima VM used the original pinned Ubuntu Noble x86-64 image
(`sha256:ffe6203da54deeb6db5d2a98a83f9ec8e55f149d3f7ba622e1abe5fa966ee3d6`),
booted as Ubuntu 24.04.4 LTS with 1 vCPU, 1 GiB RAM, and no swap.
Lima 2.2.0 used the Virtualization.framework backend on macOS 15.8.3.
The guest reported an Intel Core i9-9980HK CPU and ran Temurin 25.0.4.1+1
and PostgreSQL 18.7.
The database used `C.UTF-8` collation, 128 MiB shared buffers, 4 MiB
work memory, and 100 maximum connections. Each application read from a
disposable database initialized with the same PetClinic PostgreSQL schema
and data tracked in this repository. Both benchmark databases granted only
read access to the test role. The reports retain the fixture and schema
fingerprints.

## Verification

The final CoilBase build passed its Maven verification, with 17 tests passed
and nine PostgreSQL tests skipped because the build had no test database.
A follow-up Maven verification against the disposable VM PostgreSQL instance
passed all 26 tests, including the nine PostgreSQL tests.
The packaged smoke check and shared H2 and PostgreSQL HTTP contracts ran on
the VM against the final CoilBase and Spring Boot 4.2.1 packages, including
committed rows and persistence after restart. The contract confirmed the
documented flash-message difference. Contract writes used dedicated
databases outside the timed runs.

The dependency comparison isolates the CoilBase and Spring Boot upgrades
on unchanged application source. The release comparison measures the final
PetClinic application against the same Spring deployment. Both reports use
four rounds each, with every deployment starting first equally often within
its own run. The workload is short, sequential, and read-only. Treat
between-run differences as descriptive because the two comparisons ran in
successive blocks. The original preview4 report used PostgreSQL 18.6 and
different measurement windows.
