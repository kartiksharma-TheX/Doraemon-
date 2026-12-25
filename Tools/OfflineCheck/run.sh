#!/bin/bash
# Runs the rule tests in seconds, without Unity and without a .NET SDK. Run from the repository root.
# The runtime comes from PyPI (dotnetcore2), the C# compiler from npm (Roslyn) and OpenSSL 1.1, which that runtime needs, from an old PyPI wheel.
# Tests that need the engine are left out; those run before every cloud build.
set -e
n=${OFFLINE_NET:-$HOME/.cache/nightpost-net}
if [ ! -f "$n/ready" ]; then bash Tools/OfflineCheck/get-net.sh; fi
OFFLINE_NET=$n LD_LIBRARY_PATH=$n/ssl exec python3 Tools/OfflineCheck/run.py "$@"
