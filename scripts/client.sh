source env.sh
area="$W/client"
mkdir -p "$area"/{src,client}
find "$area/src" "$area/client" -maxdepth 1 -type f -name '*.blood' -delete
cp src/*.blood "$area/src/"
cp examples/blood/*.blood "$area/client/"
printf 'Workspace { members: ["src", "client"] }\n' > "$area/workspace.blood"
export BLOOD_DB="${GLOBIN_CACHE:?Run bash build.sh}/client-db"
cd "$area/client"
blood test
