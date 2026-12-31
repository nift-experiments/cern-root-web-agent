#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
cp .nift/config.v424.json .nift/config.json
echo "Active config: Nift v4.24 compatibility (no task graph)"
