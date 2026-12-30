#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
python3 src/layout.py
python3 src/atlas.py
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b -t 3 --factory-startup --python-exit-code 1 -P src/build.py
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b -t 3 --factory-startup --python-exit-code 1 -P src/check.py
python3 src/package.py
