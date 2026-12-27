# PetClinic upgrade plan for CoilBase 0.5.0

PetClinic now uses the published CoilBase 0.5.0 dependency.

Keep PetClinic recognizable to a Spring developer. Preserve the public pages,
form submissions, validation, redirects, JSON, fixture data and database writes.
Use the [migration notes](migration.md) and [shared contract](../contract/README.md)
to distinguish intentional differences from regressions.

## 1. Establish a version-only baseline

- [x] Build the same port at `1d479fc` with Preview 4 and 0.5.0-SNAPSHOT.
  Keep the Avaje HTTP API and generator paired at 3.12.1. The new CoilBase
  dependency brings Jex 3.7 and Jackson 2.22.4. No application rewrite was needed.
- [x] Keep the original Spring PetClinic revision and change its Boot parent
  from 4.1.0 to 4.2.1 in a [separate build](../benchmark/snapshots/0.5.0/README.md).
  Run the shared H2 checks, including committed rows and restart.
- [x] Record a [local H2 pilot](../benchmark/snapshots/0.5.0/README.md#local-h2-pilot).
- [x] Run the [PostgreSQL contract](../benchmark/snapshots/0.5.0/README.md#postgresql-contract)
  on disposable databases before measuring on the dedicated VM. Both H2 and
  PostgreSQL now check the known flash-message difference.

## 2. Keep the deployment small

- [x] Move H2, PostgreSQL and the SLF4J provider to runtime scope. The demo,
  database tests and deployment still need the drivers. Verify that all 22
  runtime library files match the version-only build byte for byte.
- Keep HikariCP for the pool, Caffeine for bounded CSRF and flash sessions,
  JTE for precompiled views and Avaje HTTP for generated routes. The generated
  adapters use `jakarta.inject.Singleton`. Keep its API provided and the
  Avaje injection plugin excluded.
- [ ] Review driver and pool updates separately against the Boot reference.
  Boot resolves H2 2.5.252, PostgreSQL JDBC 42.7.15 and HikariCP 7.1.0.
  Test an existing H2 demo database copy before changing its driver.
  Preserve both database options in the standard package.

## 3. Adopt CoilBase conventions where they help

Choose conventions that preserve Spring PetClinic workflows and make the
migration easier to follow. Keep the comparison focused on the resources
needed to serve those workflows.

- [x] Start with [AppConfig](../src/main/java/pvrlabs/coilbase/samples/petclinic/AppConfig.java).
  Read settings through `ConfigProperties` before opening the pool. Keep the
  existing environment names, port range including zero, empty H2 credentials
  and secure-cookie default. Document [property precedence](../README.md#startup-settings).
  Test malformed port and cookie settings. The typed boolean parser accepts only lowercase
  `true` or `false`, a behavior change from `Boolean.parseBoolean`.
- Keep constructor wiring in `PetClinicApplication`, generated controllers,
  static resources and one shared database context. Keep write transactions
  in `ClinicService`. Extract a configuration factory only when a test needs
  to replace a collaborator. CoilBase already closes the primary datasource.
  There is no background worker requiring lifecycle listeners.
- Keep the existing anonymous sessions, CSRF and flash behavior. Browser
  login, API tokens and pac4j would change the public workflow. Avoid adding
  a security module solely to demonstrate it.

## 4. Test one data-access change at a time

Keep the domain relationships, ordering and repository operations close to
Spring PetClinic's JPA model. Use straightforward JDBC queries where they
simplify loading or avoid repeated work. Prefer a readable migration over
further tuning for benchmark results.

- [x] Batch specialty reads in `VetRepository`. H2 and PostgreSQL tests
  verify two queries for vets and specialties on a cache miss. HTML
  pagination adds a count and skips both data queries for an empty page. Preserve vet
  and specialty order, empty specialties, page boundaries and JSON.
- [x] Map Spring's cached full and paged `findAll` reads to
  [Caffeine in the repository](migration.md#replacing-cacheable-with-caffeine).
  Verify immutable values and zero SQL on repeated reads. Keep the
  [uncached control and results](../benchmark/snapshots/0.5.0/README.md#vet-cache-experiment).
- [x] Batch visits in `ClinicService.findOwner`. With 13 pets the H2 test
  counted 15 queries before batching and three after. H2 and PostgreSQL
  tests verify three queries, two for owners without pets, visit order,
  pets without visits and rollback. Write boundaries are unchanged.

## 5. Record the release comparison

- [x] Run both CoilBase versions and both Spring parents on the same VM in
  the [dependency comparison](../benchmark/snapshots/0.5.0/2026-12-27-327e020/dependency-comparison/README.md).
- [x] Replace the snapshot with published CoilBase 0.5.0.
- [x] Repeat the contract and measurement on the final artifacts in the
  [release comparison](../benchmark/snapshots/0.5.0/2026-12-27-327e020/release-comparison/README.md).
  Retain the candidate record and link the release chart from the README.
