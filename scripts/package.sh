# Build only the parser and bindings. No comparison engines needed.
source env.sh
"$PY" scripts/steps.py --check
bash scripts/cli.sh
if [[ "$1" == cli ]];then exit 0;fi
bash scripts/native.sh
if [[ "$1" == test ]];then
    bash scripts/lang-run.sh test
    bash scripts/client.sh
    bash scripts/native-check.sh
    "$PY" scripts/cli-smoke.py
    "$PY" scripts/stream_smoke.py
    "$PY" scripts/ast_examples.py verify
    "$PY" scripts/syntax_matrix.py verify
fi
