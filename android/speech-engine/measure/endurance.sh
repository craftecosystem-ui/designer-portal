#!/usr/bin/env bash
set -euo pipefail

probe="$1"; models="$2"; clips="$3"; out="$4"
mkdir -p "$out"
run() {
  local name="$1"; shift
  timeout 600 "$probe" --name "$name" --model "$models/hi-mr-ur.tzf" --vad "$models/silero_vad.onnx" --language hi --mode live "$@" > "$out/$name.json" \
    || echo "{\"run\":\"$name\",\"stopped\":$?}" >> "$out/$name.json"
}
run slow-talk-upstream --repeat 10 --clock-rate 16 --clock-step 0 --longest-open 0 "$clips/hi_in-1.wav" &
run slow-talk-guarded --repeat 10 --clock-rate 16 "$clips/hi_in-1.wav" &
wait
run buzz-upstream --buzz-seconds 60 --clock-step 0 --longest-open 0 "$clips/hi_in-1.wav" &
run buzz-guarded --buzz-seconds 60 "$clips/hi_in-1.wav" &
wait
probe_file() { run "$1" --mode file "${@:2}" "$clips"/hi_in-1.wav "$clips"/hi_in-2.wav "$clips"/hi_in-3.wav; }
probe_file file-lead-in-none --lead-in 0 &
probe_file file-lead-in-half &
probe_file file-drained-each-push --drain-each 1 &
wait
run live-default "$clips"/hi_in-1.wav "$clips"/hi_in-2.wav "$clips"/hi_in-3.wav &
run live-full-processor --low-cpu 0 "$clips"/hi_in-1.wav "$clips"/hi_in-2.wav "$clips"/hi_in-3.wav &
wait
cat "$out"/*.json
