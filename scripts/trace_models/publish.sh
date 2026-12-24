#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "usage: $0 LOCAL_FILE KEY REPLACE(true|false)" >&2
  exit 2
fi
file="$1"; key="$2"; replace="$3"
: "${BUCKET:?BUCKET is required}"
check_only="${CHECK_ONLY:-false}"
plan="${PLAN:-/dev/null}"
here="$(cd "$(dirname "$0")" && pwd)"

sha="$(sha256sum "$file" | cut -d' ' -f1)"
bytes="$(stat -c%s "$file")"
existing="$(aws s3api head-object --bucket "$BUCKET" --key "$key" --query 'Metadata.sha256' --output text 2>/dev/null || true)"

record() {
  printf '%s\t%s\t%s\t%s\n' "$1" "$key" "$sha" "$file" >> "$plan"
  echo "$key: $2"
}

action=new
if [ -n "$existing" ] && [ "$existing" != "None" ]; then
  if [ "$existing" = "$sha" ]; then
    record same "already published with this digest ($sha, $bytes bytes)"
    exit 0
  fi
  if [ "$replace" = "true" ]; then
    action=replace
  elif [ "${key##*.}" = "onnx" ]; then
    published="$(mktemp)"
    trap 'rm -f "$published"' EXIT
    aws s3 cp "s3://$BUCKET/$key" "$published" --only-show-errors --no-progress
    stored="$(sha256sum "$published" | cut -d' ' -f1)"
    if [ "$stored" != "$existing" ]; then
      echo "::error::$key records SHA-256 $existing but its bytes hash to $stored"
      exit 1
    fi
    if python -I "$here/same_model.py" "$published" "$file"; then
      record equivalent "published as $existing; this build ($sha) differs only in the exporter's version stamp, so the published file stays"
      exit 0
    fi
    echo "::error::$key is already published as $existing, and this build made a different model ($sha). Published keys are immutable; dispatch with replace to supersede them."
    exit 1
  else
    echo "::error::$key is already published as $existing, and this build made $sha. Published keys are immutable; dispatch with replace to supersede them."
    exit 1
  fi
fi

if [ "$check_only" = "true" ]; then
  record "$action" "would be published ($sha, $bytes bytes)"
  exit 0
fi
aws s3 cp "$file" "s3://$BUCKET/$key" --only-show-errors --no-progress \
  --metadata "sha256=$sha" --content-type application/octet-stream
check="$(aws s3api head-object --bucket "$BUCKET" --key "$key" --query '[ContentLength, Metadata.sha256]' --output text)"
if [ "$check" != "$bytes	$sha" ]; then
  echo "::error::$key reads back as '$check', expected '$bytes $sha'"
  exit 1
fi
record "$action" "published ($sha, $bytes bytes)"
