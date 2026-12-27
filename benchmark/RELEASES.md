# Running a PetClinic release comparison

Run this for each CoilBase release and again after a material JVM, dependency
or application change. Prepare the upgrade on a feature branch. Include
the PetClinic changelog entry, numeric results and charts in the release PR
and merge into `main` after verification and review.
Use the same application source to isolate library
upgrades. Keep the [version index](snapshots/README.md) append-only and keep
AOT separate. Run commands from the PetClinic repository root on macOS or
Linux with Java 25, Maven, Python 3.10 or newer and `lsof`. Keep the scripts directory
together. Each launch checks the port before starting Java and verifies
that the live JVM owns the listener immediately after readiness. A missing
or ambiguous listener fails the run. The port check cannot reserve a port
across JVM startup. Use a dedicated host.

The release runner records `petclinic-http-v1`, JVM flags, script hashes
and sampling parameters. AOT has its own `petclinic-aot-v1` protocol.
Increment the relevant version when readiness, workload, fixture policy,
JVM policy or measurement windows change. Keep older unversioned evidence
separate. Compare matching parameters even within one protocol.

## Prepare the applications

Build each CoilBase version in a separate checkout with `mvn clean package`.
Keep each thin application JAR beside its complete `lib/` directory. Use the
same application fixtures across variants. Run the [shared contract](../contract/README.md)
before timing. For the current reference, follow the [Spring build and H2 checks](snapshots/0.5.0/README.md).
Extract the Spring executable once with the same Java version used for timing.

```sh
java -Djarmode=tools -jar "$spring/target/spring-petclinic-4.0.0-SNAPSHOT.jar" \
  extract --destination "$spring/extracted"
export SPRING_JAR="$spring/extracted/spring-petclinic-4.0.0-SNAPSHOT.jar"
export CANDIDATE_JAR="$PWD/target/petclinic-1.0-SNAPSHOT.jar"
```

Set `PREVIOUS_JAR` to the prior port build. Keep results in a new private
directory for each run. The command accepts two or more JARs, with at least
one per framework. It identifies versions from the adjacent libraries.
To measure a change of Spring parent, append the previous extracted Spring
JAR. For two builds of the same library version, run separate comparisons
against the same reference and record the application revisions.

## Local H2 check

```sh
python3 benchmark/scripts/compare.py results/h2-0.5.0 \
  "$PREVIOUS_JAR" "$CANDIDATE_JAR" "$SPRING_JAR" --quiet-seconds 5
```

Each launch gets a disposable H2 database initialized before timing with
the port's schema and data and the deployment's own driver. Use an isolated
host with no production credentials or JVM overrides. The client uses
loopback and a fresh port. Jex may listen on other interfaces.
Use `--rounds 1 --cycles 2 --quiet-seconds 3` for a quick harness check.

## PostgreSQL release run

Use the [dedicated Linux environment](REPRODUCING.md) and prepared, separate
`petclinic_spring` and `petclinic_coil` databases on 127.0.0.1 port 5432.
Ensure `psql` is available. Set `PETCLINIC_PERF_PASSWORD` privately and use
`--user` if the role differs from `petclinic`. Use a dedicated read-only
role with access to both fixtures. Initialize both databases from the same
[PostgreSQL schema and data](../src/test/resources/postgres/). No schema
differences are expected in this series. Use a new output directory on disk.

Before starting any JVM, the runner compares ordered SHA-256 fingerprints
of all seven tables, including the vet-specialty links, and catalog
fingerprints of columns, constraints and indexes. It checks expected row
counts, owner 1, server settings and collation. Each launch rechecks its
database before and after measurement. Results include hashes and settings,
without raw rows. Verify fixture provenance separately because two identically
modified databases can match. If schema differences are intentional, document
the DDL and rationale and keep that experiment in a separate series.

```sh
python3 benchmark/scripts/compare.py results/pg-0.5.0 \
  "$PREVIOUS_JAR" "$CANDIDATE_JAR" "$SPRING_JAR" --postgres
```

Defaults are three rotating rounds, 20 cycles and ten quiet seconds.
Use a multiple of the deployment count for balanced starting positions.
The JVM uses Serial GC and a 64–256 MiB heap. Readiness checks the complete
owner page before warmup. The runner samples RSS every second during the
launch. The historical root-first workload and separate owner probe used
different timing windows. Compare like runs within this series.

## Review and publish

1. Inspect failures, fixture checks, version pins, response sizes, quiet
   sample counts and per-launch variation. Keep failed runs private for
   diagnosis. The runner refuses to overwrite an existing directory.
2. Review `review/README.md`, `review/results.json` and `review/comparison.svg` for publication.
   The JSON includes deployment file names, hashes and platform metadata.
   Keep logs, launch commands, credentials, host paths and raw captures private.
3. Copy the three reviewed files into a new
   `benchmark/snapshots/<version>/<date>-<revision>/` directory. Add source
   commits, patches, dependency trees, contract outcomes, hardware, database
   settings and limitations in a sibling `inputs.md`. Link the run and inputs
   from the [index](snapshots/README.md) in the release PR. Preserve earlier
   measurements and identify pilots explicitly. Publish after review.
4. To reproduce the report, copy `results.json` into an empty directory and
   run `python3 benchmark/scripts/report.py /path/to/results.json`. It creates
   a sibling README and SVG chart and refuses to replace existing files.
