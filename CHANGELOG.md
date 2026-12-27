# PetClinic changelog

## Unreleased

- Upgrade to CoilBase 0.5.0.
- Read startup settings through CoilBase `ConfigProperties`. JVM system
  properties take precedence over environment variables, and the secure-cookie
  setting accepts only lowercase `true` or `false`.
- Batch visits on owner detail pages and specialties on vet pages and in vet
  JSON. Cache the full vet list and valid vet pages with Caffeine.
- Add a reproducible release comparison runner with tables and charts. See
  the [CoilBase 0.5.0 VM results](benchmark/snapshots/0.5.0/2026-12-27-327e020/release-comparison/README.md)
  and [comparison history](benchmark/snapshots/README.md).

## Initial reference application

- Port the Spring PetClinic owner, pet, visit and veterinarian workflows to
  CoilBase 0.1.0-preview4, with generated Avaje routes, explicit SQL repositories
  and JTE templates.
- Add an H2 demo, PostgreSQL support and a thin deployment archive.
- Publish the original [PostgreSQL comparison](benchmark/README.md) and the
  subsequent [JVM AOT experiment](benchmark/aot-experiment/README.md).
