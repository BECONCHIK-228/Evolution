#!/bin/bash
set -eu
project="$(cd "$(dirname "$0")/../../../.." && pwd)"
export ROUTE10_QA="$(mktemp -d "${TMPDIR:-/tmp}/route10-qa.XXXXXX")"
cp "$project/Tools/City/Route10/qa/plan.json" "$ROUTE10_QA/plan.json"
unity="${UNITY:-/Applications/Unity/Hub/Editor/6000.3.31f1/Unity.app/Contents/MacOS/Unity}"
printf 'QA output: %s\n' "$ROUTE10_QA"
if [ "${1:-}" = --capture ]; then
 "$unity" -batchmode -quit -projectPath "$project/Game" -executeMethod Panos.CityEditor.Route10QA.Capture -logFile "$ROUTE10_QA/capture.log"
elif [ "${1:-}" = --vehicle ]; then
 "$unity" -batchmode -projectPath "$project/Game" -executeMethod Panos.CityEditor.Route10QA.PhotoPlay -logFile "$ROUTE10_QA/vehicle.log"
else
 "$unity" -batchmode -nographics -projectPath "$project/Game" -executeMethod Panos.CityEditor.Route10QA.Run -logFile "$ROUTE10_QA/run.log"
 grep 'ROUTE10_FINAL' "$ROUTE10_QA/run.log"
fi
