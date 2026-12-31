"""Scores a large model on Workers AI. python -m baselines.large https://address/of/baselines/large/worker

Uses the first 100 test messages, to stay well inside the free 10,000 Neurons a day.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen

from eval.run import evaluate
from train.prompt import with_examples

MODEL = "@cf/openai/gpt-oss-120b"


def ask(url: str, text: str) -> str:
    body = {"model": MODEL, "messages": with_examples(text), "max_tokens": 900, "reasoning_effort": "low", "temperature": 0}
    for _ in range(3):
        try:
            request = Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "ordertuner-eval/1.0"})
            with urlopen(request, timeout=90) as answer:
                return (json.load(answer)["choices"][0]["message"]["content"] or "").strip()
        except OSError as error:
            print("again:", str(error)[:100], file=sys.stderr)
    return ""


if __name__ == "__main__":
    def answer(texts: list[str]) -> list[str]:
        with ThreadPoolExecutor(6) as pool:
            return list(pool.map(lambda t: ask(sys.argv[1], t), texts))

    evaluate("large", answer, note=f"{MODEL}, four examples in the prompt, first 100 test messages", limit=100)
