# PetClinic upgrade plan for CoilBase 0.5.0

**Availability:** Unreleased (0.5.0-SNAPSHOT).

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
- [ ] Run the PostgreSQL contract on disposable databases before measuring
  on the dedicated VM. Retain the known flash-message difference in the checks.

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

- [ ] Start with [AppConfig](../src/main/java/pvrlabs/coilbase/samples/petclinic/AppConfig.java).
  Read settings through `ConfigProperties` before opening the pool. Keep the
  existing environment names, port range including zero, empty H2 credentials
  and secure-cookie default. Document property precedence. Test malformed
  port and cookie settings. The typed boolean parser accepts only lowercase
  `true` or `false`, a behavior change from `Boolean.parseBoolean`.
- [ ] Evaluate optional Basic-protected diagnostics as a small counterpart
  to Spring Actuator. Leave them disabled by default and during the baseline.
  Require credentials when enabled. Test failed startup without credentials,
  401 and authenticated access on the index and individual routes, and
  continued anonymous access to the clinic. Keep secrets and patient data
  out of diagnostic output. Measure enabled mode separately.
- Keep constructor wiring in `PetClinicApplication`, generated controllers,
  static resources and one shared database context. Keep write transactions
  in `ClinicService`. Extract a configuration factory only when a test needs
  to replace a collaborator. CoilBase already closes the primary datasource.
  There is no background worker requiring lifecycle listeners.
- Keep the existing anonymous sessions, CSRF and flash behavior. Browser
  login, API tokens and pac4j would change the public workflow. Avoid adding
  a security module solely to demonstrate it.

## 4. Test one data-access change at a time

- [ ] Start with `VetRepository.withSpecialties`. It runs one specialties
  query per vet. Batch by vet ID for the selected page or full list. Preserve
  vet order, specialty order, empty specialties, page boundaries and JSON.
  Verify a bounded query count on both databases.
- [ ] Separately evaluate parity with Spring's cached `findAll` and paged
  reads using the existing Caffeine dependency. Keep cached values immutable,
  bound the cache and define expiry. Compare cold and warm results with
  caching on and off. Keep the original uncached comparison accessible.
- [ ] Check `ClinicService.findOwner` with an owner having many pets.
  Batch visits only if query counts warrant it. Verify visit order and pets
  without visits. Preserve write boundaries and rollback tests.

## 5. Record the release comparison

- [ ] Follow the [versioned comparison protocol](../benchmark/snapshots/README.md).
  Run the old and new CoilBase builds and both Spring parents on one machine.
  Measure application changes separately from dependency upgrades.
- [ ] Replace the snapshot with published 0.5.0 when available. Repeat the
  contract and measurement on the final artifacts, retain the candidate
  record, then update the README chart with the exact run and environment.
