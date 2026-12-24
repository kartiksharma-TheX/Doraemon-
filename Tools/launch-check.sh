#!/bin/bash
# Installs an APK on the connected Android device, starts it, waits for the title screen, then starts a new game and walks.
# Fails if the app dies, never gets there, or draws one flat colour. It cannot judge whether the picture is right: look at the screenshots.
# Usage: launch-check.sh game.apk output-folder
set -u
apk=$1 out=$2 id=com.nightpost.game
mkdir -p "$out"

finish() {
  adb logcat -d > "$out/logcat.txt"
  grep -E " Unity |CRASH|FATAL|libc  *:|Vulkan|ActivityManager.*nightpost" "$out/logcat.txt" | grep -vE "Access denied|Unity   : *$|: (UnityEngine|System|Nightpost)\.[A-Za-z.<>+]*[:(<]" | cut -c1-300 | tail -400 | tee "$out/unity.txt"
  echo "$2" | tee "$out/result.txt"
  [ "$1" = 0 ] || echo "::error title=The APK did not launch::$2"
  # The emulator sometimes hangs while it shuts down and holds the job until its time is up. Everything is written by now, so after a minute it is made to stop.
  setsid bash -c 'sleep 60; pkill -KILL -f [q]emu-system; pkill -KILL -f [c]rashpad_handler' > /dev/null 2>&1 < /dev/null &
  exit "$1"
}
shot() { adb exec-out screencap -p > "$out/$1.png"; }
alive() { [ -n "$(adb shell pidof $id)" ]; }
# "am start" returns before Android has made the process, so wait for it. Otherwise the first check calls a game that is still starting dead.
start() {
  adb shell am start -n "$activity" "$@"
  for _ in $(seq 30); do alive && return; sleep 1; done
  finish 1 "Android never started the app. am start $*"
}
# Places are fractions of the screen. A long press, because a software renderer may draw only a few frames a second.
press() { adb shell input swipe $((W * $1 / 1000)) $((H * $2 / 1000)) $((W * $3 / 1000)) $((H * $4 / 1000)) "$5"; }

echo "device ABIs: $(adb shell getprop ro.product.cpu.abilist)"
adb install -r "$apk" || finish 1 "The APK would not install."
adb logcat -G 16M; adb logcat -c
activity=$(adb shell cmd package resolve-activity --brief -c android.intent.category.LAUNCHER $id | tail -1 | tr -d '\r')
start
sleep 10

for _ in $(seq 120); do
  adb logcat -d | grep -q "NIGHTPOST READY" && break
  alive || finish 1 "The app closed before the title screen."
  sleep 5
done
adb logcat -d | grep -q "NIGHTPOST READY" || { shot 1-title; finish 1 "No title screen after 10 minutes."; }

sleep 20
shot 1-title
alive || finish 1 "The app reached the title screen and then closed."
# Raw pixels, 4 bytes each after a short header. A real title screen has text on it, so more than one colour.
adb exec-out screencap > /tmp/raw
read -r W H colours <<< "$(python3 -c "import struct; d = open('/tmp/raw','rb').read(); w, h = struct.unpack('<II', d[:8]); d = d[16:]; print(w, h, len({d[i:i+3] for i in range(0, len(d) - 3, 4 * 97)}))")"
echo "screen: $W x $H, colours: $colours"
[ "$colours" -gt 8 ] || finish 1 "The screen is blank."

press 797 594 797 594 200; sleep 5; shot 1-title          # "Got it", on the box Android puts over the first full-screen app
press 100 519 100 519 700
# The opening plays through by itself. It ends with a line in the log, so nothing below depends on how fast this machine is.
cut=""
for i in $(seq 130); do
  cut=$(adb logcat -d | grep -o 'NIGHTPOST CUTSCENE cs01 END.*' | tr -d '\r'); [ -n "$cut" ] && break
  alive || finish 1 "The app closed during the opening."
  [ $((i % 3)) = 1 ] && shot "1-opening-$(printf %02d "$i")"
  sleep 5
done
[ -n "$cut" ] || finish 1 "The opening did not finish."
sleep 40; shot 2-new-game
press 90 640 90 640 700; sleep 25; shot 3-street          # Go on
press 750 400 550 400 1500; sleep 10; shot 4-turned
press 140 740 140 560 12000; sleep 10; shot 5-walked
press 750 400 450 400 1500; sleep 10; shot 6-turned-again
alive || finish 1 "The app reached the title screen and closed after New game was pressed."
title=$(adb logcat -d | grep -o 'NIGHTPOST READY.*' | head -1)

# The tour: a second start, where the game walks through every sky by itself and logs each stop.
adb logcat -d > "$out/logcat-play.txt"
adb shell am force-stop $id; adb logcat -c
start -e tour 1
seen=0
for _ in $(seq 2400); do
  stops=$(adb logcat -d | grep -o 'NIGHTPOST TOUR .*' | tr -d '\r')
  now=$(echo "$stops" | grep -c 'NIGHTPOST TOUR')
  if [ "$now" -gt "$seen" ]; then
    name=$(echo "$stops" | tail -1 | cut -d' ' -f3)
    seen=$now
    [ "$name" = END ] && break
    sleep 2; shot "tour-$(printf %02d "$now")-$name"
  fi
  alive || finish 1 "The app closed during the tour, after: $(echo "$stops" | tail -1)"
  sleep 1
done
[ "${name:-}" = END ] || finish 1 "The tour did not finish. Last stop: ${name:-none}"
finish 0 "Launched. $title. $cut. Tour finished, $((seen - 1)) stops. $(echo "$stops" | grep -o '[^ ]* sound .*' | tr '\n' ',')"
