source env.sh
dir="$W/native"
mkdir -p "$dir"
find "$dir" -maxdepth 1 -type f -name '*.blood' -delete
cp src/*.blood "$dir/"
cp native/*.blood "$dir/"
cd "$dir"
export BLOOD_DB="${GLOBIN_CACHE:?Run bash build.sh}/native-db"
blood build globin --emit staticlib --release --opt 3 --symbols --lto full --emit-header "$W/bin/globin_abi.h" -o "$W/bin/libglobin.a"
cd "$ROOT"
