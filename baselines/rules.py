"""A plain rule parser: a word list, number words, units and a few patterns. No model.

It only knows the spellings that are in the training data, plus close misspellings.
"""

import difflib
import re

from data.make import NUMBERS, UNITS, catalogue

_strip = str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789")
WORDS = {w.lower(): p["name"] for p in catalogue() if not p["new"] for script in p["train"].values() for w in script}
LONGEST = max(len(w.split()) for w in WORDS)
NUMBER = {w.lower().translate(_strip): q for table in NUMBERS.values() for q, words in table.items() for w in words}
UNIT = {w.lower(): u for table in UNITS.values() for u, words in table.items() for w in words}
STOP = {"mat", "cancel", "no", "not", "nahi", "na", "hata", "remove", "मत", "नहीं", "कैंसल", "हटा", "ના", "નથી", "કેન્સલ"}
RANGE = {"-", "to", "ya", "ke", "या", "કે"}


def split(text: str) -> list[str]:
    text = text.lower().translate(_strip)
    text = re.sub(r"(\d)([^\W\d])", r"\1 \2", text)
    return re.findall(r"\d+/\d+|\d+(?:\.\d+)?|½|k\.g\.|[^\W\d_][^\s,+.]*|-", text)


def tokens_of(part: str) -> list[tuple]:
    """(kind, value, word) for each word that the lists know."""
    words, at, found = split(part), 0, []
    while at < len(words):
        two = " ".join(words[at : at + 2])
        if " " in two and two in NUMBER:
            found.append(("number", NUMBER[two], two))
            at += 2
            continue
        size = next((n for n in range(min(LONGEST, len(words) - at), 0, -1) if " ".join(words[at : at + n]) in WORDS), 0)
        word = " ".join(words[at : at + size]) if size else words[at]
        if size:
            found.append(("name", WORDS[word], word))
        elif word in NUMBER or re.fullmatch(r"\d+(?:\.\d+)?", word):
            found.append(("number", NUMBER[word] if word in NUMBER else float(word), word))
        elif word in UNIT:
            found.append(("unit", UNIT[word], word))
        elif word in STOP:
            found.append(("stop", word, word))
        elif word in RANGE:
            found.append(("range", word, word))
        elif len(word) > 4 and (close := difflib.get_close_matches(word, WORDS, 1, 0.84)):
            found.append(("name", WORDS[close[0]], word))
        at += max(size, 1)
    return found


def rules(text: str) -> dict:
    items, unclear = [], []
    for part in re.split(r",|\n|\+|\baur\b|\band\b|\bane\b|(?<!\S)(?:और|અને)(?!\S)", text, flags=re.IGNORECASE):
        found = tokens_of(part)
        names = [i for i, f in enumerate(found) if f[0] == "name"]
        amount_first = bool(found) and found[0][0] == "number"
        for n, at in enumerate(names):
            if len(names) == 1:
                near = found
            elif amount_first:
                near = found[names[n - 1] + 1 if n else 0 : at]
            else:
                near = found[at + 1 : names[n + 1] if n + 1 < len(names) else len(found)]
            numbers = [i for i, f in enumerate(near) if f[0] == "number"]
            if any(near[i + 1][0] == "range" and near[i + 2][0] == "number" for i in numbers if i + 2 < len(near)):
                unclear.append(part.strip())
                continue
            item = {"name": found[at][1], "qty": None, "unit": None, "action": "add"}
            if numbers:  # after "2 kilo no 3 kilo" the last amount counts
                units = [f[1] for f in near if f[0] == "unit"]
                item |= {"qty": near[numbers[-1]][1], "unit": units[-1] if units else None}
            elif any(f[0] == "stop" for f in near):
                item["action"] = "remove"
            items.append(item)
    return {"items": items, "unclear": unclear}
