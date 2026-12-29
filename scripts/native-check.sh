source env.sh
cmp "$W/bin/globin_abi.h" include/globin_abi.h
"$PY" scripts/header.py --check
for lang in c c++;do
    compiler=clang; dialect=c11
    if test "$lang" = c++;then compiler=clang++; dialect=c++20;fi
    for source in examples/parse.c examples/visit.c examples/values.c examples/editor.c tests/native.c tests/visit.c tests/values.c tests/names.c tests/editor.c;do
        "$compiler" -x "$lang" -std="$dialect" -Iinclude -mcpu=apple-m4 -O3 -Wall -Wextra -Werror -c "$source" -o "$W/tmp/abi.o"
        "$compiler" -mcpu=apple-m4 "$W/tmp/abi.o" "$W/bin/libglobin.a" -o "$W/bin/example-$(dirname "$source")-$(basename "$source" .c)-$lang"
        "$W/bin/example-$(dirname "$source")-$(basename "$source" .c)-$lang"
    done
done
