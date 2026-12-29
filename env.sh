set -eu
export ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$ROOT"
export W="$ROOT/.work"
mkdir -p "$W"/{downloads,cache,bin,home,tmp,blood}
export PY=python3.13 HOME="$W/home" TMPDIR="$W/tmp"
export XDG_CACHE_HOME="$W/cache" CLANG_MODULE_CACHE_PATH="$W/cache/clang"
export PYTHONDONTWRITEBYTECODE=1 BLOOD_DB="${GLOBIN_CACHE:?Run bash build.sh}/blood-db" BLOOD_HOME="$W/home/.blood"
export PATH="$W/blood/bin:$W/blood:$PATH"
export BLOOD_CPU=apple-m4
