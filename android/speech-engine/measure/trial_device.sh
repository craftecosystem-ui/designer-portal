#!/usr/bin/env bash
set -euo pipefail

apks="$1"; tools="$2"; out="$3"; memory="$4"
mkdir -p "$out"
adb shell getconf PAGE_SIZE | sed 's/^/page size /'
adb shell cat /proc/meminfo | head -3
total="$(adb shell cat /proc/meminfo | awk '/^MemTotal/ {print int($2 / 1024)}')"
if [ "$total" -gt "$memory" ] || [ "$total" -lt "$((memory * 8 / 10))" ]; then
  echo "::error::The emulator has $total MB, not the $memory MB asked for"
  exit 1
fi
adb shell nproc | sed 's/^/processors /'
adb install -r -g "$apks/speech-trial.apk"
adb install -r -g "$apks/speech-trial-test.apk"
for _ in $(seq 1 20); do
  adb logcat -b all -c
  sleep 6
  kills="$(adb logcat -d -b all | grep -c 'lowmemorykiller: Kill' || true)"
  [ "$kills" -eq 0 ] && break
done
echo "low-memory kills in the last six seconds before the test: $kills"
for attempt in 1 2; do
  adb logcat -b all -c
  adb shell am instrument -w com.designprototype.workshop.speechtrial.test/androidx.test.runner.AndroidJUnitRunner | tee "$out/instrument.txt"
  adb logcat -d -v raw -s SPEECHTRIAL | tee "$out/trial.txt"
  [ -s "$out/trial.txt" ] && break
  adb logcat -d -b all | grep "lowmemorykiller: Kill 'com.designprototype.workshop.speechtrial'" || break
  echo "::warning::Android ended the trial app at start on attempt $attempt, before the engine ran"
  sleep 20
done
grep -Eq '^OK \([0-9]+ tests?\)' "$out/instrument.txt"

folder=/data/local/tmp/speech
adb shell mkdir -p "$folder"
adb push "$tools"/speech-probe "$tools"/hi-mr-ur.tzf "$tools"/silero_vad.onnx "$tools"/hi_in-1.wav "$tools"/hi_in-2.wav "$tools"/hi_in-3.wav "$folder/" > /dev/null
adb shell chmod 755 "$folder/speech-probe"
for mode in live file; do
  paced=0
  [ "$mode" = live ] && paced=1
  adb shell "cd $folder && ./speech-probe --name native-$mode --mode $mode --paced $paced --language hi --model hi-mr-ur.tzf --vad silero_vad.onnx hi_in-1.wav hi_in-2.wav hi_in-3.wav" | tee "$out/native-$mode.json"
  grep -q '"clip":"hi_in-3.wav"' "$out/native-$mode.json"
done
