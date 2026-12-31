"""Fills the results table in README.md from results/*.json. python scripts/results_table.py"""

import json
from pathlib import Path

ROWS = [("rules", "Plain rules", "0", "none"), ("untrained", "Small model, not tuned (Qwen3 0.6B)", "1.5 GB", "laptop GPU"),
        ("large", "Large model (gpt-oss-120b)", "", "Workers AI"), ("supervised", "**Small model, tuned**", "1.5 GB", "laptop GPU"),
        ("grpo", "Small model, tuned + GRPO", "1.5 GB", "laptop GPU"), ("browser", "**Tuned, 4-bit, in the browser**", "357 MB", "laptop's built-in graphics")]


def percent(value: float) -> str:
    return f"{value * 100:.0f}%"


def main() -> None:
    lines = ["| | Exact orders, first 100 of the test | Exact orders, 60 hand-written | Item F1, hand-written | Size | Time for one message |", "| --- | --- | --- | --- | --- | --- |"]
    for name, title, size, where in ROWS:
        path = Path(f"results/{name}.json")
        if not path.exists():
            continue
        r = json.loads(path.read_text(encoding="utf-8"))
        seconds = r["hard"].get("seconds_per_message", r["hard"].get("ms_per_message", 0) / 1000)
        time = "under 0.01 s" if seconds < 0.01 else f"{seconds:.1f} s ({where})"
        lines.append(f"| {title} | {percent(r['test']['first_100_exact'])} | {percent(r['hard']['exact_orders'])} | {r['hard']['item_f1']:.2f} | {size} | {time} |")
    lines += ["| Real customers' messages | not collected yet | | | | |"]
    readme = Path("README.md")
    text = readme.read_text(encoding="utf-8")
    start, end = text.index("<!-- table -->"), text.index("<!-- /table -->")
    readme.write_text(text[:start] + "<!-- table -->\n" + "\n".join(lines) + "\n" + text[end:], encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
