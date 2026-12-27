#!/usr/bin/env bash
# Execute on the PetClinic guest as root after smoke and preflight.
set -euo pipefail
[[ $# == 3 ]] || { echo 'usage: run-rounds.sh DEPLOYMENT_DIR MANIFEST NEW_OUTPUT_DIR' >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
deploy=$1
manifest=$2
out=$3
[[ ! -e "$out" ]] || { echo 'output already exists' >&2; exit 1; }
mkdir "$out"
cp "$manifest" "$out/deployment.json"
python3 "$here/verify-deployment.py" "$deploy" "$out/deployment.json"
sha256sum "$here"/{train.py,measure.py,run-rounds.sh,verify-deployment.py,analyze.py} "$here"/../scripts/{fixture.py,launch.py} > "$out/scripts.sha256"
: "${PETCLINIC_AOT_PASSWORD:?set PETCLINIC_AOT_PASSWORD}"
printf '%s\n' "$(date -u +%FT%TZ)" > "$out/started.txt"
cat /proc/sys/kernel/random/boot_id > "$out/boot-id.txt"
java -version > "$out/java.txt" 2>&1
java -Xms64m -Xmx256m -XX:+UseSerialGC -XX:+PrintFlagsFinal -version > "$out/jvm-flags.txt" 2>&1
fixture() {
  python3 "$here/../scripts/fixture.py"
}
fixture > "$out/fixture.json"
variants=(spring-old spring-current spring-aot coilbase coilbase-aot)
for round in 1 2 3; do
  for position in 0 1 2 3 4; do
    index=$(( (position + round - 1) % 5 ))
    variant=${variants[$index]}
    label="r${round}-${variant}"
    [[ $(fixture) == "$(cat "$out/fixture.json")" ]] || { echo 'fixture mismatch' >&2; exit 1; }
    printf '%s %s\n' "$(date -u +%FT%TZ)" "$label" | tee -a "$out/order.txt"
    python3 "$here/measure.py" "$variant" "$deploy" "$out/$label" --database petclinic_aot_measure
    [[ $(fixture) == "$(cat "$out/fixture.json")" ]] || { echo 'fixture changed' >&2; exit 1; }
  done
done
python3 "$here/verify-deployment.py" "$deploy" "$out/deployment.json"
sha256sum --check "$out/scripts.sha256"
printf '%s\n' "$(date -u +%FT%TZ)" > "$out/completed.txt"
