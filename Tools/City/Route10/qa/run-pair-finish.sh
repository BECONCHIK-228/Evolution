#!/bin/bash
set -eu
project="$(cd "$(dirname "$0")/../../../.." && pwd)"
export ROUTE10_QA="$(mktemp -d "${TMPDIR:-/tmp}/route10-pair-finish-qa.XXXXXX")"
cp "$project/Tools/City/Route10/qa/"{plan.json,junction-corners-before.json,median-before.json,frontage-walk-before.json,pair-road-before.json,pair-shared-road-before.json,pair-spacing-before.json} "$ROUTE10_QA/"
unity="${UNITY:-/Applications/Unity/Hub/Editor/6000.3.31f1/Unity.app/Contents/MacOS/Unity}"
printf 'QA output: %s\n' "$ROUTE10_QA"
if [ "${1:-}" = --capture ]; then
 "$unity" -batchmode -quit -projectPath "$project/Game" -executeMethod Panos.CityEditor.Route10QA.CapturePairFinish -logFile "$ROUTE10_QA/capture.log"
else
 export ROUTE10_SNAPSHOT=pair-geometry-after.json
 "$unity" -batchmode -nographics -projectPath "$project/Game" -executeMethod Panos.CityEditor.Route10QA.RunPairFinish -logFile "$ROUTE10_QA/run.log"
 grep '^ROUTE10_FINAL' "$ROUTE10_QA/run.log"
 python3 "$project/Tools/City/Route10/qa/audit_native_pairs.py" "$ROUTE10_QA/pair-geometry-after.json" "$ROUTE10_QA/pair-spacing-after.json" "$ROUTE10_QA/pair-spacing-before.json"
fi
