#!/usr/bin/env bash
set -euo pipefail

probe="$1"; models="$2"; clips="$3"
run() {
  local name="$1" kernel="$2" cores="$3" threads="$4"; shift 4
  TINYASR_KERNEL="$kernel" taskset -c "$cores" "$probe" --name "$name" --model "$models/hi-mr-ur.tzf" --vad "$models/silero_vad.onnx" \
    --language hi --threads "$threads" "$@" "$clips"/hi_in-1.wav "$clips"/hi_in-2.wav "$clips"/hi_in-3.wav
}
for kernel in neon dot i8mm; do
  run "file-$kernel-1core-beam4" "$kernel" 0 1 --mode file
done
run file-dot-1core-beam1 dot 0 1 --mode file --beam 1
run file-dot-2cores-beam4 dot 0,1 2 --mode file
for rate in 1 5 14; do
  run "live-dot-1core-clock-x$rate" dot 0 1 --mode live --clock-rate "$rate"
  run "live-dot-2cores-clock-x$rate" dot 0,1 2 --mode live --clock-rate "$rate"
done
run live-neon-1core-clock-x14 neon 0 1 --mode live --clock-rate 14
