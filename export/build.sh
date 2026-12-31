#!/usr/bin/env bash
# From the merged model to the files that the page downloads. bash export/build.sh
set -e
export PYTHONUTF8=1
PY=${PYTHON:-python}
# The builder expects the newer way of writing "no scaling" for positions.
$PY - <<'PY'
import json
from pathlib import Path

path = Path("export/out/merged/config.json")
config = json.loads(path.read_text(encoding="utf-8"))
config["rope_scaling"] = {"rope_type": "default"}
path.write_text(json.dumps(config, indent=1), encoding="utf-8")
PY
$PY -m onnxruntime_genai.models.builder -i export/out/merged -o export/out/tuned -p int4 -e webgpu -c export/cache \
  --extra_options block_size=32 accuracy_level=4 shared_embeddings=true
$PY -m export.pack export/out/tuned public/model
