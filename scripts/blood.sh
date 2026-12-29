source env.sh
v=0.0.25
archive="blood-$v-macos-arm64.tar.gz"
file="$W/downloads/$archive"
if ! test -f "$file";then
    curl --proto '=https' -fsSL --retry 5 --max-time 700 "https://github.com/anomalyco/blood/releases/download/v$v/$archive" -o "$file.part"
    mv "$file.part" "$file"
fi
echo "d480f13c805a11a829297fd5dcc9cb0cef71fbcbbacae87725dd3edaabdbe566  $file" | shasum -a 256 -c -
mkdir -p "$W/blood"
if ! test -x "$W/blood/blood"; then
  tar -xzf "$file" -C "$W/blood"
fi
blood --version
