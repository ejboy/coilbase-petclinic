# CoilBase PetClinic

A [CoilBase](https://github.com/PVRLabs/coilbase) port of [Spring PetClinic](https://github.com/spring-projects/spring-petclinic/tree/500158f732419217507c7656904b8e6aa1bcc0d6), using explicit services, SQL and JTE templates. This is a reference application, not a production-hardened deployment.

The application supports owner search and editing, pets, visits, and veterinarian pages. It uses Avaje Jex routes, Jdbi-backed repositories, explicit service transactions and JTE templates. The [migration guide](docs/migration.md) traces the rewrite from JPA relationships to batched SQL and shows [how the port replaces `@Cacheable` with Caffeine](docs/migration.md#replacing-cacheable-with-caffeine). The [shared HTTP contract](contract/README.md) compares representative workflows with the pinned Spring application.

![CoilBase PetClinic - Much Java. Less RAM.](docs/images/cover.jpg)

## Latest benchmark

On an Ubuntu 24.04 VM with 1 vCPU, 1 GiB RAM and PostgreSQL 18.7, PetClinic
on CoilBase 0.5.0 reached the database-backed owner page in a median 2.28
seconds and used 125.62 MiB of quiet RSS. Spring Boot 4.2.1 took 14.38
seconds and used 298.84 MiB. The comparison covers complete applications
under a short, read-only workload. See the [release report](benchmark/snapshots/0.5.0/2026-12-27-327e020/release-comparison/README.md)
for the ranges and per-path latency.

![Database-backed readiness, quiet application RSS and deployment size on the release benchmark VM](benchmark/snapshots/0.5.0/2026-12-27-327e020/release-comparison/comparison.svg)

The [PetClinic changelog](CHANGELOG.md) tracks application changes. The
[release comparison index](benchmark/snapshots/README.md) includes the
original PostgreSQL comparison, the dependency-only runs and the separate
JVM AOT experiment.

![Owner detail page showing the sample Franklin fixture](docs/images/owner.png)

The owner detail page uses the sample data and static assets from Spring PetClinic.

## Run locally

Requires Java 25 and Maven. Maven resolves CoilBase `0.5.0` from the PVR Labs Maven repository.
See the [upgrade plan](docs/coilbase-0.5.0-plan.md) and [comparison inputs](benchmark/snapshots/0.5.0/2026-12-27-327e020/inputs.md) for the exact revisions.
Then run from this directory:

```sh
./run.sh
```

Open http://localhost:8080. The script builds the application and initializes a dedicated H2 database in `.demo-db/` on first launch. Subsequent launches preserve changes. If `PETCLINIC_DB` is set, the script uses that database without initializing it; configure its schema and credentials separately. The application never initializes its schema automatically. Set `PORT`, `PETCLINIC_DB_USER` and `PETCLINIC_DB_PASSWORD` as needed. For the local H2 demo, the script defaults `PETCLINIC_SECURE_COOKIE` to `false` for HTTP. With an external database, the application keeps its secure-cookie default unless explicitly configured.

## Startup settings

The application reads JVM system properties first, then the named environment
variables, then the defaults below. An empty value stops lookup. The secure-cookie setting
accepts only lowercase `true` or `false`. A typo or mixed case now fails startup
instead of silently changing cookie security. The local demo script sets its
own environment values as described above.

| JVM property | Environment variable | Application default |
| --- | --- | --- |
| `petclinic.db.url` | `PETCLINIC_DB` | `jdbc:h2:mem:petclinic;DB_CLOSE_DELAY=-1` |
| `petclinic.db.user` | `PETCLINIC_DB_USER` | Empty |
| `petclinic.db.password` | `PETCLINIC_DB_PASSWORD` | Empty |
| `petclinic.port` | `PORT` | 8080 (0–65535, zero selects a free port) |
| `petclinic.secure-cookie` | `PETCLINIC_SECURE_COOKIE` | `true` |

## Build and deploy

`mvn clean package` runs the tests and produces the thin executable JAR in `target/`, its runtime dependencies in `target/lib/`, and `target/petclinic-1.0-SNAPSHOT-deployment.tar.gz`. The archive contains the JAR, `lib/` and license notices. Extract it and run `java -jar petclinic-1.0-SNAPSHOT.jar` with a configured, initialized database. It does not include fixtures or initialize the database.

For PostgreSQL, create a disposable database and initialize it with `src/test/resources/postgres/schema.sql` and `data.sql` using `psql`; set `PETCLINIC_DB` to its JDBC URL and configure credentials. PostgreSQL tests run when `PETCLINIC_TEST_POSTGRES_URL`, `PETCLINIC_TEST_POSTGRES_USER` and `PETCLINIC_TEST_POSTGRES_PASSWORD` are set for a disposable database whose user can create and drop schemas. Otherwise they are skipped.

Run `python3 scripts/check.py` after packaging for isolated H2 HTTP and restart checks. Sessions and flash are in-memory and single-process; restarts discard them. The application does not provide authentication.

Static assets and fixtures derive from the pinned upstream project. See [third-party notices](THIRD-PARTY-NOTICES.md) and the [benchmark report](benchmark/README.md) for measured-artifact details.
