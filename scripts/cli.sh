source env.sh
cd src
blood build globin.main --release --opt 3 --symbols --lto full -o "$W/bin/globin"
