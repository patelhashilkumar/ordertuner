"""The exact text the model sees. web/src/prompt.ts builds the same."""

import json

from data.make import catalogue

MODEL = "Qwen/Qwen3-0.6B"
END = "<|im_end|>"

RULES = """You turn a shop order into JSON. The order may mix Hindi, Gujarati and English in any script.
Answer only with JSON like this:
{"items":[{"name":"atta","qty":1,"unit":"kg","action":"add"}],"unclear":[]}
name: one of the shop's names below. For anything else, the customer's own word in small letters. qty: a number or null.
unit: kg, g, l, ml, piece, packet, dozen or null. action: "remove" when the customer does not want the item, else "add".
aadha = 0.5, dedh = 1.5, dhai = 2.5, pav = 0.25. If an amount is corrected, use the last one.
If an amount is a range such as "2-3 kilo", leave that item out and copy those words into unclear.
If nothing is ordered, answer {"items":[],"unclear":[]}.
The shop's names: NAMES"""

EXAMPLES = [
    ("aadha kilo adrak aur 2 packet namak", {"items": [{"name": "ginger", "qty": 0.5, "unit": "kg", "action": "add"}, {"name": "salt", "qty": 2, "unit": "packet", "action": "add"}], "unclear": []}),
    ("गाजर 1 किलो नहीं 2 किलो", {"items": [{"name": "carrot", "qty": 2, "unit": "kg", "action": "add"}], "unclear": []}),
    ("1-2 કિલો કેરી, પાપડ ના મોકલતા", {"items": [{"name": "papad", "qty": None, "unit": None, "action": "remove"}], "unclear": ["1-2 કિલો કેરી"]}),
    ("dukan khuli hai?", {"items": [], "unclear": []}),
]


def dump(order: dict) -> str:
    return json.dumps(order, ensure_ascii=False, separators=(",", ":"))


def tuned(text: str) -> str:
    """The short prompt for the tuned model: it needs no instructions."""
    return f"<|im_start|>user\n{text}<|im_end|>\n<|im_start|>assistant\n"


def with_examples(text: str) -> list[dict]:
    """The long prompt for models that were not tuned."""
    names = ", ".join(p["name"] for p in catalogue() if not p["new"])
    chat = [{"role": "system", "content": RULES.replace("NAMES", names)}]
    for message, order in EXAMPLES:
        chat += [{"role": "user", "content": message}, {"role": "assistant", "content": dump(order)}]
    return [*chat, {"role": "user", "content": text}]
