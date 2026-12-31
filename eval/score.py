"""Scores an answer against the right order. 1 kg equals 1000 g, order does not matter, broken JSON scores 0."""

import json
import re
from collections import defaultdict

BASE = {"kg": ("g", 1000), "g": ("g", 1), "l": ("ml", 1000), "ml": ("ml", 1), "dozen": ("piece", 12), "piece": ("piece", 1), "packet": ("packet", 1), None: (None, 1)}
ACTIONS = {"add", "remove"}


def parse(text: str) -> dict | None:
    """The order inside a model's answer, or None unless it has exactly the agreed shape."""
    try:
        order = json.loads(text)
        items, unclear = order["items"], order["unclear"]
        good = set(order) == {"items", "unclear"} and isinstance(items, list) and all(isinstance(u, str) for u in unclear)
        for item in items:
            qty = item["qty"]
            good = good and set(item) == {"name", "qty", "unit", "action"} and isinstance(item["name"], str) \
                and (qty is None or (isinstance(qty, (int, float)) and not isinstance(qty, bool) and 0 < qty < 1e5)) \
                and item["unit"] in BASE and item["action"] in ACTIONS
        return order if good else None
    except (ValueError, KeyError, TypeError):
        return None


def tidy(name: str) -> str:
    return re.sub(r"\s+", " ", name.lower().strip())


def lines(order: dict) -> dict[tuple, float | None]:
    """(name, unit, action) -> amount in the smallest unit. The same item twice is added up."""
    out: dict[tuple, float | None] = defaultdict(float)
    for item in order["items"]:
        unit, times = BASE[item["unit"]]
        key = (tidy(item["name"]), unit, item["action"])
        if item["qty"] is None or out[key] is None:
            out[key] = None
        else:
            out[key] = round(out[key] + item["qty"] * times, 3)
    return dict(out)


def quotes(quote: str, phrase: str) -> bool:
    """A quote may leave out the product or add a little, but it must hold every number of the unclear amount."""
    if quote in phrase:
        numbers = re.findall(r"\d+", phrase)
        return bool(numbers) and re.findall(r"\d+", quote) == numbers or 2 * len(quote) >= len(phrase) and not numbers
    return phrase in quote and len(quote) <= 2 * len(phrase)


def unclear_found(got: list[str], want: list[str]) -> int:
    """How many unclear phrases were quoted. Each quote counts once."""
    left, found = [tidy(u) for u in got], 0
    for phrase in map(tidy, want):
        match = next((u for u in left if u and quotes(u, phrase)), None)
        if match is not None:
            left.remove(match)
            found += 1
    return found


def score(answer: str, want: dict) -> dict[str, float]:
    """exact: the whole order is right. hit, extra, missed: single lines, for F1."""
    got = parse(answer)
    right = lines(want)
    if got is None:
        return {"exact": 0, "valid": 0, "hit": 0, "extra": 0, "missed": len(right)}
    mine = lines(got)
    hit = sum(1 for key, amount in mine.items() if key in right and right[key] == amount)
    exact = mine == right and unclear_found(got["unclear"], want["unclear"]) == len(want["unclear"]) == len(got["unclear"])
    return {"exact": int(exact), "valid": 1, "hit": hit, "extra": len(mine) - hit, "missed": len(right) - hit}


def total(rows: list[dict[str, float]]) -> dict[str, float]:
    hit, extra, missed = (sum(r[k] for r in rows) for k in ("hit", "extra", "missed"))
    return {"exact_orders": round(sum(r["exact"] for r in rows) / len(rows), 4),
            "item_f1": round(2 * hit / max(1, 2 * hit + extra + missed), 4),
            "valid_json": round(sum(r["valid"] for r in rows) / len(rows), 4), "messages": len(rows)}
