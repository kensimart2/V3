#!/usr/bin/env bash
cd "$(dirname "$(readlink -f "$0")")"
export PATH="$PWD/.tools/node/bin:$PATH"
exec node scripts/watchdog.mjs
