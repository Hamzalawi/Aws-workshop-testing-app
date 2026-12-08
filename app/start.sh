#!/usr/bin/env bash
# Installs the requirements and runs both apps. Stop with Ctrl+C.

set -e
cd "$(dirname "$0")"

# Install the venv package if it is missing (Debian/Ubuntu).
if ! python3 -c "import ensurepip" 2>/dev/null; then
    version=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    sudo apt update
    sudo apt install -y "python${version}-venv"
fi

# Create the environment, or recreate it if a previous attempt left it incomplete.
if [ ! -x venv/bin/pip ]; then
    rm -rf venv
    python3 -m venv venv
fi
source venv/bin/activate
pip install -r requirements.txt

# Admin login: ask for a password instead of using a default one.
export ADMIN_USER="${ADMIN_USER:-admin}"
if [ -z "$ADMIN_PASSWORD" ]; then
    read -rsp "Choose an admin password: " ADMIN_PASSWORD
    echo
fi
export ADMIN_PASSWORD

python admin_app.py &
admin_pid=$!
trap 'kill "$admin_pid"' EXIT

python public_app.py