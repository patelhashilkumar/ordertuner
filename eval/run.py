"""Scores something that turns messages into answers. python -m eval.run rules"""

import json
import sys
import time
from pathlib import Path

from eval.score import score, total

SETS = ("test", "hard")


def read(name: str) -> list[dict]:
    return [json.loads(x) for x in Path(f"data/{name}.jsonl").read_text(encoding="utf-8").splitlines()]


def evaluate(name: str, answer, sets=SETS, note: str = "", limit: int | None = None) -> dict:
    """`answer` takes a list of messages and gives a list of texts."""
    out = {"model": name, "note": note}
    for part in sets:
        rows = read(part)[:limit]
        started = time.perf_counter()
        answers = answer([r["text"] for r in rows])
        seconds = time.perf_counter() - started
        scores = [score(a, r["order"]) for a, r in zip(answers, rows, strict=True)]
        out[part] = {**total(scores), "ms_per_message": round(seconds * 1000 / len(rows), 1)}
        if part == "test":  # the part that every model was scored on, the slow ones too
            out[part]["first_100_exact"] = total(scores[:100])["exact_orders"]
        for kind in ("latin", "hindi", "gujarati"):
            some = [s for s, r in zip(scores, rows, strict=True) if r.get("script") == kind]
            if some:
                out[part][kind] = total(some)["exact_orders"]
        fresh = [s for s, r in zip(scores, rows, strict=True) if r.get("new_products")]
        if fresh:
            out[part]["with_new_products"] = total(fresh)["exact_orders"]
        out[part]["answers"] = answers
        out[part]["wrong"] = [{"text": r["text"], "want": r["order"], "got": a} for s, r, a in zip(scores, rows, answers, strict=True) if not s["exact"]][:50]
        print(name, part, {k: v for k, v in out[part].items() if k not in ("wrong", "answers")}, flush=True)
    Path(f"results/{name}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__" and sys.argv[1] == "rules":
    from baselines.rules import rules

    evaluate("rules", lambda texts: [json.dumps(rules(t), ensure_ascii=False) for t in texts])
