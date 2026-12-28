#!/usr/bin/env bash
# Compiles the game's scripts and tests without Unity. Exit 0 when there is no compile error. Started from the repository root.
set -e
cd "$(dirname "$0")/../.."
export OFFLINE_NET="${OFFLINE_NET:-$HOME/.cache/nightpost-net}"
if [ ! -f "$OFFLINE_NET/ready" ]; then bash Tools/OfflineCheck/get-net.sh; fi
LD_LIBRARY_PATH=$OFFLINE_NET/ssl exec python3 Tools/OfflineCheck/compile.py
