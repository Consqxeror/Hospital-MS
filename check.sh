#!/bin/sh
set -eu
export TEST_SQLITE=$(mktemp)
python -c "import os,sqlite3;sqlite3.connect(os.environ['TEST_SQLITE']).executescript(open('schema.sql').read())"
uvicorn server:app --port 18032 &
pid=$!
trap 'kill "$pid" || true; rm -f "$TEST_SQLITE"' EXIT
sleep 2
ASTERWELL_URL=http://127.0.0.1:18032 python test_live.py
