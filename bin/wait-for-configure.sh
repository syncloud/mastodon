#!/bin/bash

retry=0
retries=600
APP=mastodon
NEXT=/snap/$APP/current/version
CURRENT=/var/snap/$APP/current/version
while ! diff -q $NEXT $CURRENT > /dev/null 2>&1; do
    if [[ $retry -gt $retries ]]; then
        echo "waiting for snap configure failed after $retry attempts (current: $(cat $CURRENT 2>/dev/null), next: $(cat $NEXT))"
        exit 1
    fi
    retry=$((retry + 1))
    echo "waiting for snap configure $retry/$retries (current: $(cat $CURRENT 2>/dev/null), next: $(cat $NEXT))"
    sleep 2
done
echo "snap is configured ($(cat $NEXT))"
