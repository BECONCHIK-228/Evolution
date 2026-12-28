#!/bin/bash
set -eu
project="$(cd "$(dirname "$0")/../../../.." && pwd)"
export ROUTE10_QA="$(mktemp -d "${TMPDIR:-/tmp}/route10-smoothing-qa.XXXXXX")"
cp "$project/Tools/City/Route10/qa/plan.json" "$project/Tools/City/Route10/qa/junction-corners-before.json" "$ROUTE10_QA/"
unity="${UNITY:-/Applications/Unity/Hub/Editor/6000.3.31f1/Unity.app/Contents/MacOS/Unity}"
printf 'QA output: %s\n' "$ROUTE10_QA"
if [ "${1:-}" = --capture ]; then
 "$unity" -batchmode -quit -projectPath "$project/Game" -executeMethod Panos.CityEditor.Route10QA.CaptureSmoothing -logFile "$ROUTE10_QA/capture.log"
else
 export ROUTE10_SNAPSHOT=rail-geometry-final.json
 "$unity" -batchmode -nographics -projectPath "$project/Game" -executeMethod Panos.CityEditor.Route10QA.RunSmooth -logFile "$ROUTE10_QA/run.log"
 grep '^ROUTE10_FINAL' "$ROUTE10_QA/run.log"
fi
