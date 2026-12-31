#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
cp .nift/config.v425.json .nift/config.json
echo "Active config: Nift v4.25 primary with task graph"
