"""Scores what eval/browser.mjs saved, with the same scorer as every other model. python -m eval.browser"""

import json
from pathlib import Path

from eval.run import read
from eval.score import score, total

if __name__ == "__main__":
    saved = json.loads(Path("results/browser-answers.json").read_text(encoding="utf-8"))
    out = {"model": "browser", "note": "4-bit, in Chrome with WebGPU", "device": saved["device"], "load_seconds": round(saved["load_seconds"], 1)}
    for name in ("test", "hard"):
        rows, answers = read(name), saved[name]["answers"]
        scores = [score(a, r["order"]) for a, r in zip(answers, rows, strict=False)]
        out[name] = {**total(scores), "first_100_exact": total(scores[:100])["exact_orders"], **{k: saved[name][k] for k in ("tokens_per_second", "seconds_per_message")},
                     "wrong": [{"text": r["text"], "want": r["order"], "got": a} for s, r, a in zip(scores, rows, answers, strict=False) if not s["exact"]]}
        print(name, {k: v for k, v in out[name].items() if k != "wrong"})
    Path("results/browser.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
