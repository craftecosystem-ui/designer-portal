#!/usr/bin/env bash
set -euo pipefail

native="$1"; models="$2"; clip="$3"
arm32="$native/target/armv7-unknown-linux-gnueabihf/release/speech-probe"
arm64="$native/target/release/speech-probe"
args=(--model "$models/hi-mr-ur.tzf" --vad "$models/silero_vad.onnx" --language hi --mode file "$clip")
export TINYASR_KERNEL=neon
if "$arm32" --name arm32-direct "${args[@]}"; then
  "$arm64" --name arm64-direct "${args[@]}"
else
  echo "This processor does not run 32-bit programs"
  qemu-arm "$arm32" --name arm32-qemu "${args[@]}" &
  qemu-aarch64 -L / "$arm64" --name arm64-qemu "${args[@]}" &
  wait
fi
