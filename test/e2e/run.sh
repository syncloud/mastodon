#!/bin/bash -e

DIR=$(cd "$(dirname "$0")" && pwd)
cd "$DIR"

SPEC=${1:?usage: run.sh <spec>}

export PLAYWRIGHT_APP_DOMAIN=mastodon.bookworm.com
export PLAYWRIGHT_DEVICE_USER=user
export PLAYWRIGHT_DEVICE_PASSWORD=Password1
export PLAYWRIGHT_PROJECT=desktop
export PLAYWRIGHT_ARTIFACT_DIR=/drone/src/artifact/screenshots

${DIR}/../../apt.sh curl
${DIR}/wait-app.sh ${PLAYWRIGHT_APP_DOMAIN}
APP_IP=$(getent hosts ${PLAYWRIGHT_APP_DOMAIN} | awk '{print $1; exit}')
echo "${APP_IP} auth.${PLAYWRIGHT_APP_DOMAIN#*.}" >> /etc/hosts
${DIR}/../../retry.sh npm ci --no-audit --no-fund
npx playwright test --project=${PLAYWRIGHT_PROJECT} "$SPEC"
