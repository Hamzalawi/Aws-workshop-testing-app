#!/usr/bin/env bash
# Installs the requirements and runs both apps locally. Stop with Ctrl+C.

set -e
cd "$(dirname "$0")"

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Local admin login (set these variables beforehand to use your own).
export ADMIN_USER="${ADMIN_USER:-admin}"
export ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin}"

python admin_app.py &
admin_pid=$!
trap 'kill "$admin_pid"' EXIT

python public_app.py
