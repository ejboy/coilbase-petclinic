# CoilBase PetClinic

A [CoilBase](https://github.com/PVRLabs/coilbase) port of [Spring PetClinic](https://github.com/spring-projects/spring-petclinic/tree/500158f732419217507c7656904b8e6aa1bcc0d6), using explicit services, SQL and JTE templates. This is a reference application, not a production-hardened deployment.

The application supports owner search and editing, pets, visits, and veterinarian pages. It uses Avaje Jex routes, Jdbi-backed repositories, explicit service transactions and JTE templates. The [migration guide](docs/migration.md) traces the rewrite from JPA relationships to batched SQL and shows [how the port replaces `@Cacheable` with Caffeine](docs/migration.md#replacing-cacheable-with-caffeine). The [shared HTTP contract](contract/README.md) compares representative workflows with the pinned Spring application.

In the original PostgreSQL experiment with CoilBase 0.1.0-preview4 and Spring Boot 4.1.0, the CoilBase application reached a database-backed owner page in a median 2.63 seconds, compared with 19.76 seconds for Spring. Application RSS medians were 125.9 MiB and 304.4 MiB respectively. These results compare complete applications under one short exploratory workload. They do not measure framework overhead or production capacity. See the [benchmark](benchmark/README.md) for the method, results and limitations.

The [release comparison index](benchmark/snapshots/README.md) tracks results by CoilBase version.

A separate [JVM AOT experiment](docs/aot-experiment.md) measures Spring Boot and CoilBase with trained caches and discusses the deployment tradeoffs.

![Comparison of database-backed owner response, application RSS and deployment size for Spring and CoilBase PetClinic](docs/images/results.svg)

Owner response is the median of three launches from the separate database-readiness follow-up. RSS is the median during the workload and quiet interval. Deployment size includes the uncompressed application JAR and runtime libraries. Each chart has its own zero-based scale.


![Owner detail page showing the sample Franklin fixture](docs/images/owner.png)

The owner detail page uses the sample data and static assets from Spring PetClinic.

## Run locally

Requires Java 25 and Maven. This branch uses CoilBase `0.5.0-SNAPSHOT`.
First run `mvn clean install` in a [CoilBase 0.5.0 checkout](https://github.com/PVRLabs/coilbase/tree/release/0.5.0).
See the [upgrade plan](docs/coilbase-0.5.0-plan.md) and [comparison inputs](benchmark/snapshots/0.5.0/README.md) for the exact revisions.
Then run from this directory:

```sh
./run.sh
```

Open http://localhost:8080. The script builds the application and initializes a dedicated H2 database in `.demo-db/` on first launch. Subsequent launches preserve changes. If `PETCLINIC_DB` is set, the script uses that database without initializing it; configure its schema and credentials separately. The application never initializes its schema automatically. Set `PORT`, `PETCLINIC_DB_USER` and `PETCLINIC_DB_PASSWORD` as needed. For the local H2 demo, the script defaults `PETCLINIC_SECURE_COOKIE` to `false` for HTTP. With an external database, the application keeps its secure-cookie default unless explicitly configured.

## Startup settings

**Availability:** Unreleased (0.5.0-SNAPSHOT).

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
