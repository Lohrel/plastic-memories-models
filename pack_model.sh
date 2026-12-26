#!/bin/sh
# Builds what players install: one zip per platform, and the folder the all-in-one jar carries.
#
#   ./pack_model.sh clean-56m-v12 coarse-v7 packs/ route-v2
#
# The router (last, optional) turns on the full cascade in the mod: gate, router, skills (ADR 014).
#
# Writes packs/plastic-memories-decision-model-<platform>.zip, each holding decision-model/ to be
# unpacked into .minecraft/config/plastic_memories/, and packs/bundle/, for the mod's
#   ./gradlew bundledJar -PdecisionModelBundle=<...>/packs/bundle
# natives/<platform>/ must hold that platform's libraries (ONNX Runtime's from its jar, the
# tokenizer's from publish.djl.ai). Uses <skills dir>/tokenizer.json when present, else natives/tokenizer.json.
set -e
skills="$1"; coarse="$2"; out="$3"; route="$4"
[ -f "$skills/model-int8.onnx" ] && [ -f "$coarse/model-int8.onnx" ] || { echo "usage: $0 <skills dir> <coarse dir> <out dir>"; exit 1; }
here="$(cd "$(dirname "$0")" && pwd)"
tok_src="$skills/tokenizer.json"
[ -f "$tok_src" ] || tok_src="$here/natives/tokenizer.json"
[ -f "$tok_src" ] || { echo "missing tokenizer.json in $skills or $here/natives/"; exit 1; }
platforms="linux-x64 windows-x64"
mkdir -p "$out"
out="$(cd "$out" && pwd)"

# The bundle: every platform's libraries side by side, and a manifest of names and checksums.
bundle="$out/bundle"
rm -rf "$bundle"
mkdir -p "$bundle"
cp "$skills/model-int8.onnx" "$bundle/model.onnx"
cp "$coarse/model-int8.onnx" "$bundle/coarse.onnx"
if [ -n "$route" ]; then
    [ -f "$route/model-int8.onnx" ] || { echo "missing $route/model-int8.onnx"; exit 1; }
    cp "$route/model-int8.onnx" "$bundle/route.onnx"
fi
cp "$tok_src" "$bundle/tokenizer.json"
for platform in $platforms; do
    mkdir -p "$bundle/native/$platform"
    cp "$here/natives/$platform/"* "$bundle/native/$platform/"
done
{
    echo "id=$(basename "$skills")+$(basename "$coarse")${route:+"+$(basename "$route")"}"
    (cd "$bundle" && find . -type f ! -name bundle.properties | sed 's|^\./||' | sort | while read -r name; do
        echo "file.$name=$(sha256sum "$name" | cut -d' ' -f1)"
    done)
} > "$bundle/bundle.properties"
echo "wrote $bundle"

for platform in $platforms; do
    stage="$(mktemp -d)"
    mkdir -p "$stage/decision-model/native"
    cp "$bundle/model.onnx" "$bundle/coarse.onnx" "$bundle/tokenizer.json" "$stage/decision-model/"
    [ -f "$bundle/route.onnx" ] && cp "$bundle/route.onnx" "$stage/decision-model/"
    cp "$bundle/native/$platform/"* "$stage/decision-model/native/"
    rm -f "$out/plastic-memories-decision-model-$platform.zip"
    (cd "$stage" && python3 -m zipfile -c "$out/plastic-memories-decision-model-$platform.zip" decision-model)
    rm -rf "$stage"
    echo "wrote $out/plastic-memories-decision-model-$platform.zip"
done
