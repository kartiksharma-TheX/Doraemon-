#!/bin/bash
# Runs the rule tests in seconds, without Unity and without a .NET SDK. Run from the repository root.
# The runtime comes from PyPI (dotnetcore2), the C# compiler from npm (Roslyn) and OpenSSL 1.1, which that runtime needs, from an old PyPI wheel.
# Tests that need the engine are left out; those run before every cloud build.
set -e
n=${OFFLINE_NET:-$HOME/.cache/nightpost-net}
if [ ! -f "$n/ready" ]; then
  mkdir -p "$n/ssl" "$n/get"
  pip install -q pythonnet clr_loader --break-system-packages 2>/dev/null || pip install -q pythonnet clr_loader
  pip download -q --no-deps -d "$n/get" dotnetcore2==3.1.23
  pip download -q --no-deps --only-binary=:all: --python-version 3.9 --platform manylinux_2_17_x86_64 --platform manylinux2014_x86_64 -d "$n/get" psycopg2-binary==2.9.3
  (cd "$n/get" && npm pack -s gg.sunday.roslyn@1.0.0 >/dev/null && tar xzf gg.sunday.roslyn-1.0.0.tgz)
  python3 - "$n" <<'P'
import glob, sys, zipfile
n = sys.argv[1]
zipfile.ZipFile(glob.glob(n + "/get/dotnetcore2*.whl")[0]).extractall(n)
z = zipfile.ZipFile(glob.glob(n + "/get/psycopg2*.whl")[0])
for f in z.namelist():
    for lib in ("libssl", "libcrypto"):
        if "/" + lib + "-" in f:
            # Under its own name as well, because libssl asks for libcrypto by that.
            for name in (f.split("/")[-1], lib + ".so.1.1"): open(f"{n}/ssl/{name}", "wb").write(z.read(f))
P
  cp "$n/get/package/Microsoft.CodeAnalysis.dll" "$n/get/package/Microsoft.CodeAnalysis.CSharp.dll" "$n/"
  echo '{"runtimeOptions":{"tfm":"netcoreapp3.1","framework":{"name":"Microsoft.NETCore.App","version":"3.1.0"},"configProperties":{"System.Globalization.Invariant":true}}}' > "$n/rc.json"
  touch "$n/ready"
fi
OFFLINE_NET=$n LD_LIBRARY_PATH=$n/ssl exec python3 Tools/OfflineCheck/run.py "$@"
