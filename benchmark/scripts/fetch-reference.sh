#!/usr/bin/env bash
# Fetch a clean pinned reference into a new directory; build it separately.
set -euo pipefail
[[ $# == 1 && ! -e "$1" ]] || { echo 'usage: fetch-reference.sh NEW_DIRECTORY' >&2; exit 2; }
git clone --no-checkout https://github.com/spring-projects/spring-petclinic.git "$1"
git -C "$1" checkout --detach 500158f732419217507c7656904b8e6aa1bcc0d6
test "$(git -C "$1" rev-parse HEAD)" = 500158f732419217507c7656904b8e6aa1bcc0d6
