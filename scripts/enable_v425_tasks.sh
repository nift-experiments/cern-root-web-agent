#!/bin/sh
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cp "$DIR/.nift/config.v425.json" "$DIR/.nift/config.json"
echo "Enabled Nift v4.25 task configuration. Restore with .nift/config.v424.json if using v4.24."
