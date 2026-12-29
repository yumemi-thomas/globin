#!/bin/bash
set -eu
cd "$(dirname "$0")"
# Blood requires its compiler database outside the Git checkout.
GLOBIN_CACHE=$(mktemp -d "${TMPDIR:-/tmp}/globin.XXXXXXXX")
export GLOBIN_CACHE
trap 'rm -rf "$GLOBIN_CACHE"' EXIT
source env.sh
if [[ $# -eq 0 ]];then set -- all;fi
case "$1" in
    test|cli|all) ;;
    *) printf '%s\n' 'Usage: bash build.sh [cli|all|test]' >&2;exit 2 ;;
esac
bash scripts/blood.sh
bash scripts/package.sh "$1"
printf '%s\n' "$W/bin/globin"
if [[ "$1" != cli ]];then printf '%s\n' "$W/bin/libglobin.a";fi
