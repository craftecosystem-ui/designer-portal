#!/usr/bin/env bash
set -euo pipefail

apks="$1"; tools="$2"; out="$3"
mkdir -p "$out"
adb shell getconf PAGE_SIZE | sed 's/^/page size /'
adb shell cat /proc/meminfo | head -3
adb shell nproc | sed 's/^/processors /'
adb install -r -g "$apks/speech-trial.apk"
adb install -r -g "$apks/speech-trial-test.apk"
adb logcat -c
adb shell am instrument -w com.designprototype.workshop.speechtrial.test/androidx.test.runner.AndroidJUnitRunner | tee "$out/instrument.txt"
adb logcat -d -v raw -s SPEECHTRIAL | tee "$out/trial.txt"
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
