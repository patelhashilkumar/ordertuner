"""Turns the exported model into what the page downloads: files under 25 MiB each, the free host's limit.

python -m export.pack export/out/tuned public/model
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

import onnx

PART = 24 * 1024 * 1024


def main(source: str, out: str) -> None:
    src, dst = Path(source), Path(out)
    (dst / "onnx").mkdir(parents=True, exist_ok=True)
    model = onnx.load(src / "model.onnx", load_external_data=False)
    for tensor in model.graph.initializer:
        for entry in tensor.external_data:
            if entry.key == "location":
                entry.value = "model_q4.onnx_data"  # the name that Transformers.js expects
    # The page reads the cache size from here, so it must be a number and not a name.
    config = json.loads(Path("export/out/merged/config.json").read_text(encoding="utf-8"))
    for value in [*model.graph.input, *model.graph.output]:
        for dim in value.type.tensor_type.shape.dim:
            if dim.dim_param == "kv_cache_dim":
                dim.dim_value = config["head_dim"]
    onnx.save(model, dst / "onnx/model_q4.onnx")
    weights = (src / "model.onnx.data").read_bytes()
    parts = [weights[i : i + PART] for i in range(0, len(weights), PART)]
    for n, part in enumerate(parts):
        (dst / f"onnx/weights-{n:02d}.bin").write_bytes(part)
    for name in ("tokenizer.json", "tokenizer_config.json"):
        shutil.copy(src / name, dst / name)
    config |= {"rope_scaling": None, "transformers.js_config": {"dtype": "q4", "use_external_data_format": True, "kv_cache_dtype": {"q4": "float16"}}}
    (dst / "config.json").write_text(json.dumps(config, indent=1), encoding="utf-8")
    (dst / "generation_config.json").write_text(json.dumps({"eos_token_id": 151645, "pad_token_id": 151643}), encoding="utf-8")
    info = {"parts": len(parts), "bytes": len(weights), "sha256": hashlib.sha256(weights).hexdigest()}
    (dst / "parts.json").write_text(json.dumps(info), encoding="utf-8")
    print(info, sum(f.stat().st_size for f in dst.rglob("*") if f.is_file()) // 1_000_000, "MB in all")


if __name__ == "__main__":
    main(*sys.argv[1:])
