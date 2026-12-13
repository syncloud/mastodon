#!/bin/sh -e

for i in $(seq 1 5); do
  if "$@"; then
    exit 0
  fi
  echo "retry ${i}: $*"
  sleep 10
done

echo "failed: $*"
exit 1
