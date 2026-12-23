#!/bin/bash
# Installs an APK on the connected Android device, starts it, and waits for the title screen.
# Fails if the app dies, never gets there, or draws one flat colour.
# Usage: launch-check.sh game.apk output-folder
set -u
apk=$1 out=$2 id=com.nightpost.game
mkdir -p "$out"

finish() {
  adb logcat -d > "$out/logcat.txt"
  adb exec-out screencap -p > "$out/screen.png"
  grep -E "Unity|CRASH|FATAL|libc  *:" "$out/logcat.txt" | tail -60
  echo "$2" | tee "$out/result.txt"
  [ "$1" = 0 ] || echo "::error title=The APK did not launch::$2"
  exit "$1"
}

echo "device ABIs: $(adb shell getprop ro.product.cpu.abilist)"
adb install -r "$apk" || finish 1 "The APK would not install."
adb logcat -G 16M; adb logcat -c
adb shell monkey -p $id -c android.intent.category.LAUNCHER 1 > /dev/null
sleep 10

for _ in $(seq 120); do
  adb logcat -d | grep -q "NIGHTPOST READY" && break
  [ -n "$(adb shell pidof $id)" ] || finish 1 "The app closed before the title screen."
  sleep 5
done
adb logcat -d | grep -q "NIGHTPOST READY" || finish 1 "No title screen after 10 minutes."

sleep 20
[ -n "$(adb shell pidof $id)" ] || finish 1 "The app reached the title screen and then closed."
# Raw pixels, 4 bytes each after a short header. A real title screen has text on it, so more than one colour.
colours=$(adb exec-out screencap | python3 -c "import sys; d = sys.stdin.buffer.read()[16:]; print(len({d[i:i+3] for i in range(0, len(d) - 3, 4 * 97)}))")
echo "colours on screen: $colours"
[ "$colours" -gt 8 ] || finish 1 "The screen is blank."
finish 0 "Launched. $(adb logcat -d | grep -o 'NIGHTPOST READY.*' | head -1)"
