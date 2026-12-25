#!/usr/bin/env python3
"""Fail the build when the project violates the free, offline, single-player lock."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
problems = []

manifest_path = ROOT / "Packages" / "manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
dependencies = manifest.get("dependencies", {})
# Unity engine modules are not a reason to keep an unused networking API in the project.
for name in dependencies:
    lower = name.lower()
    if "unitywebrequest" in lower or any(token in lower for token in (
        "ads", "analytics", "iap", "purchasing", "multiplayer", "leaderboard",
        "services", "connectivity", "remoteconfig", "cloudsave",
    )):
        problems.append(f"forbidden package: {name}")

# Source-level guard for APIs that a package allow-list could otherwise miss.
api = re.compile(r"\b(UnityWebRequest|HttpClient|WebSocket|TcpClient|UdpClient|Socket|UnityAnalytics|AdsManager|IAPButton)\b")
for path in (ROOT / "Assets").rglob("*.cs"):
    text = path.read_text(encoding="utf-8", errors="replace")
    for match in api.finditer(text):
        problems.append(f"network/online API in {path.relative_to(ROOT)}: {match.group(1)}")

for path in ROOT.rglob("AndroidManifest.xml"):
    text = path.read_text(encoding="utf-8", errors="replace")
    if re.search(r"android\.permission\.(INTERNET|ACCESS_NETWORK_STATE)", text):
        problems.append(f"network permission in {path.relative_to(ROOT)}")

if problems:
    print("OFFLINE POLICY FAILED")
    for problem in sorted(set(problems)):
        print(" - " + problem)
    sys.exit(1)

print("OFFLINE POLICY OK: no networking/ads/analytics packages, online APIs, or Android network permissions")
print("Distribution lock: free-only, offline, single-player; no accounts, servers, multiplayer, ads or IAP")
